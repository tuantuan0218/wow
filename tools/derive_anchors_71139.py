# -*- coding: utf-8 -*-
# derive_anchors_71139.py <pid> — build 无关的锚点重派生（全部从 PE 头派生，零硬编码 rva）
# 1) 磁盘 Wow.exe 节表 -> .text VA/VSZ、.rdata 范围
# 2) 磁盘明文搜 "Usage: CastSpellByID(" -> 新 usage rva
# 3) 活体验证 usage 串
# 4) 活体 .text 扫 lea rip-rel -> 新 CastSpellByID_C
# 5) 活体 .text 搜校验器失败路径签名 B9 86 00 51 85 (mov ecx,0x85100086)
import ctypes, ctypes.wintypes as wt, struct, sys, re, json

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 21600
EXE = r'D:\World of Warcraft\_forever_\Wow.exe'
EXPECT = b'Usage: CastSpellByID(spellID[, target])'

# ---- 磁盘 PE 解析 ----
raw = open(EXE, 'rb').read()
e = struct.unpack_from('<I', raw, 0x3C)[0]
nsec = struct.unpack_from('<H', raw, e + 6)[0]
optsz = struct.unpack_from('<H', raw, e + 20)[0]
sec0 = e + 24 + optsz
secs = []
for i in range(nsec):
    s = sec0 + 40 * i
    name = raw[s:s+8].rstrip(b'\0').decode(errors='replace')
    vsz, va, rsz, ro = struct.unpack_from('<IIII', raw, s + 8)
    secs.append((name, va, vsz, ro, rsz))
    print(f'节 {name:<8} VA={va:#010x} VSZ={vsz:#010x} RAW={ro:#010x} RSZ={rsz:#010x}')

def rva2off(rva):
    for name, va, vsz, ro, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            return name, ro + (rva - va)
    return None, None

text = next(s for s in secs if s[0] == '.text')
TEXT_LO, TEXT_HI = text[1], text[1] + text[2]
print(f'.text 扫描范围 {TEXT_LO:#x} - {TEXT_HI:#x}')

# 磁盘搜 usage 串
m = raw.find(EXPECT)
assert m >= 0, '磁盘明文没搜到 CastSpellByID Usage 串（可能也被加密/改名）'
# 反查所属节得 rva（数据目录对齐：raw offset -> rva）
usage_rva = None
for name, va, vsz, ro, rsz in secs:
    if ro <= m < ro + rsz:
        usage_rva = va + (m - ro)
        print(f'Usage 串磁盘偏移 {m:#x} -> 节 {name} 新 rva = {usage_rva:#x}')
        break
assert usage_rva, 'Usage 串不在任何节内?'

# ---- 活体 ----
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
assert h, f'OpenProcess fail pid={PID}'

class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 1024)(); need = wt.DWORD(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MODULEINFO()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(MODULEINFO))
BASE = mi.lpBaseOfDll
print(f'pid={PID} BASE={BASE:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

s = rd(BASE + usage_rva, len(EXPECT))
usage_ok = s == EXPECT
print('活体 usage 串:', 'OK' if usage_ok else f'MISMATCH {s[:40]!r}')

# 活体 .text 扫 lea（分段）
hits = []
CH = 4 * 1024 * 1024
for off in range(TEXT_LO, TEXT_HI, CH):
    blk = rd(BASE + off, min(CH, TEXT_HI - off))
    if not blk:
        continue
    for mm in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blk):
        ia = off + mm.start()
        disp = struct.unpack_from('<i', blk, mm.start() + 3)[0]
        if ia + 7 + disp == usage_rva:
            hits.append(ia)
print(f'lea hits -> usage: {[hex(x) for x in hits]}')

# 校验器签名
vsig_hits = []
for off in range(TEXT_LO, TEXT_HI, CH):
    blk = rd(BASE + off, min(CH, TEXT_HI - off))
    if not blk:
        continue
    for mm in re.finditer(re.escape(b'\xb9\x86\x00\x51\x85'), blk):
        vsig_hits.append(off + mm.start())
print(f'校验器 mov ecx,0x85100086 签名: {[hex(x) for x in vsig_hits]}')

out = {"build": "1.60.1.71139", "pid": PID, "base": hex(BASE),
       "usage_rva": hex(usage_rva), "usage_ok": usage_ok,
       "text_lo": hex(TEXT_LO), "text_hi": hex(TEXT_HI),
       "castspellbyid_lea_rvas": [hex(x) for x in hits],
       "validator_sig_rvas": [hex(x) for x in vsig_hits]}
json.dump(out, open(r'D:\tdsh\wow\tools\anchors_71139.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
