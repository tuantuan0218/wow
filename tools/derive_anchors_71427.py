# -*- coding: utf-8 -*-
"""derive_anchors_71427.py — 1.60.1.71427 锚点派生（自包含，无需预知 usage RVA）

流程（71309 先例 39836cf 同构）：
 1) 解析磁盘 Wow.exe PE：节表 / SizeOfImage / .pdata 函数边界
 2) 磁盘搜 "Usage: CastSpellByID(spellID[, target])" → 文件偏移 → RVA
 3) 活体验证 BASE+usage_rva 处明文
 4) 活体 .text 扫 lea rip-rel → castspellbyid_lea（引用 usage 串的指令）
 5) .pdata 查 lea 所在函数 → castspellbyid_real
 6) capstone 反汇编函数头验证

用法：I:\\Python314\\python.exe derive_anchors_71427.py <pid>
输出：tools/anchors_71427.json + stdout 摘要
"""
import ctypes, struct, sys, json, re, os
from ctypes import wintypes

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 18324
EXE = r"D:\World of Warcraft\_forever_\Wow.exe"
EXPECT = b"Usage: CastSpellByID(spellID[, target])"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "anchors_71427.json")

# ---------- 磁盘 PE 解析 ----------
data = open(EXE, "rb").read()
print(f"disk exe: {EXE} ({len(data)/1e6:.1f} MB)")
e_lfanew = struct.unpack_from('<I', data, 0x3C)[0]
assert data[e_lfanew:e_lfanew+4] == b'PE\0\0', 'PE magic'
coff = e_lfanew + 4
machine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, coff)
opt = coff + 20
magic = struct.unpack_from('<H', data, opt)[0]
assert magic == 0x20B, f'not PE32+ (magic={magic:#x})'
size_image = struct.unpack_from('<I', data, opt + 56)[0]
sec_tab = opt + opt_size
sections = []
for i in range(nsec):
    off = sec_tab + i * 40
    name = data[off:off+8].rstrip(b'\0').decode('ascii', 'replace')
    vsize, vaddr, rawsize, rawptr = struct.unpack_from('<IIII', data, off + 8)
    sections.append((name, vaddr, vsize, rawptr, rawsize))
    print(f"  sec {name:8s} va={vaddr:#010x} vs={vsize:#010x} raw={rawptr:#010x}/{rawsize:#010x}")
print(f"SizeOfImage={size_image:#x}")

def file_off_to_rva(fo):
    for name, va, vs, rp, rs in sections:
        if rp <= fo < rp + rs:
            return va + (fo - rp), name
    return None, None

# usage 串搜索（全文件，防多副本）
hits = [m.start() for m in re.finditer(re.escape(EXPECT), data)]
print(f"usage string file hits: {[hex(h) for h in hits]}")
usage_rva = None
for h in hits:
    rva, sec = file_off_to_rva(h)
    if rva and sec and sec.startswith('.rdata'):
        usage_rva = rva
        print(f"usage RVA = {rva:#x} (in {sec})")
        break
if usage_rva is None and hits:
    usage_rva, sec = file_off_to_rva(hits[0])
    print(f"usage RVA = {usage_rva:#x} (in {sec}, fallback)")

# .pdata 函数边界
pdata_sec = next((s for s in sections if s[0] == '.pdata'), None)
funcs = []
if pdata_sec:
    _, va, vs, rp, rs = pdata_sec
    pd = data[rp:rp+rs]
    for i in range(len(pd) // 12):
        b, e, _ = struct.unpack_from('<III', pd, i * 12)
        if b:
            funcs.append((b, e))
    funcs.sort()
    print(f".pdata functions: {len(funcs)}")

def func_of(rva):
    for b, e in funcs:
        if b <= rva < e:
            return b, e
    return None

# ---------- 活体进程 ----------
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)  # QUERY|VM_READ
assert h, f"OpenProcess fail pid={PID} err={k32.GetLastError()}"
psapi = ctypes.WinDLL('psapi')

class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 1024)()
needed = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), ctypes.byref(mods), ctypes.sizeof(mods),
                           ctypes.byref(needed), 3)
mi = MODULEINFO()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi),
                           ctypes.sizeof(MODULEINFO))
BASE = mi.lpBaseOfDll
LIVE_SIZE = mi.SizeOfImage
print(f"pid={PID} BASE={BASE:#x} live image_size={LIVE_SIZE:#x}")

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b""

# 活体验证 usage 串
s = rd(BASE + usage_rva, len(EXPECT))
print("live usage string:", "OK" if s == EXPECT else f"MISMATCH {s[:40]!r}")

# .text 活体 lea rip-rel 扫描（用磁盘 .text 边界，防御性取 live SizeOfImage 上限）
text = next((s for s in sections if s[0] == '.text'), None)
_, tva, tvs, _, _ = text
TEXT_LO, TEXT_HI = tva, min(tva + tvs, LIVE_SIZE)
print(f"scan .text {TEXT_LO:#x}..{TEXT_HI:#x}")
hits = []
CH = 4 * 1024 * 1024
pat = re.compile(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]')
for off in range(TEXT_LO, TEXT_HI, CH):
    blk = rd(BASE + off, min(CH, TEXT_HI - off))
    if not blk:
        continue
    for m in pat.finditer(blk):
        ia = off + m.start()
        if m.start() + 7 > len(blk):
            # 块尾跨界：补读 16 字节取完整 disp
            tail = rd(BASE + ia, 16)
            if len(tail) < 7:
                continue
            disp = struct.unpack_from('<i', tail, 3)[0]
        else:
            disp = struct.unpack_from('<i', blk, m.start() + 3)[0]
        tgt = ia + 7 + disp  # RVA 域
        if tgt == usage_rva:
            hits.append(ia)
print(f"lea hits -> usage RVA: {[hex(x) for x in hits]}")

out = {"pid": PID, "base": hex(BASE), "live_image_size": hex(LIVE_SIZE),
       "usage_rva": hex(usage_rva), "usage_string_live_ok": s == EXPECT,
       "castspellbyid_lea_rvas": [hex(x) for x in hits],
       "text_lo": hex(TEXT_LO), "text_hi": hex(TEXT_HI),
       "pdata_funcs": len(funcs)}

if hits:
    fn = hits[0]
    lo, hi = max(TEXT_LO, fn - 0x100), fn + 0x40
    code = rd(BASE + lo, hi - lo)
    if code:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_64
        md = Cs(CS_ARCH_X86, CS_MODE_64)
        lines = []
        for ins in md.disasm(code, BASE + lo):
            lines.append(f"0x{ins.address - BASE:x}: {ins.mnemonic} {ins.op_str}")
            if ins.address >= BASE + fn + 0x30:
                break
        out["disasm_head"] = lines[:40]
    fr = func_of(fn)
    if fr:
        out["castspellbyid_real"] = hex(fr[0])
        out["castspellbyid_real_end"] = hex(fr[1])
        print(f"lea {fn:#x} 所在 .pdata 函数: {fr[0]:#x}..{fr[1]:#x}")

json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print(f"saved -> {OUT}")
print(json.dumps({k: v for k, v in out.items() if k != 'disasm_head'}, indent=1))
if hits and 'disasm_head' in out:
    print("--- disasm ---")
    print("\n".join(out["disasm_head"]))
