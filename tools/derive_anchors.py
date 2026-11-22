# -*- coding: utf-8 -*-
# derive_anchors.py <pid> - 新进程锚点派生（libxell 多态，代码地址每启动都变）
# 1) 找 BASE（EnumProcessModulesEx）
# 2) 验证 .rdata Usage 串（rva 0x57ce778 磁盘明文，弯跨启动稳定）
# 3) 活体 .text 扫 lea rip-rel 引用 -> 新 CastSpellByID_C rva
# 4) 反汇编函数头验证（应含 [rbp-0x30]/rcx 持有模式）
import ctypes, ctypes.wintypes as wt, struct, sys, json, re
import numpy as np
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = int(sys.argv[1])
USAGE_RVA = 0x57ce778   # "Usage: CastSpellByID(spellID[, target])"
EXPECT = b"Usage: CastSpellByID(spellID[, target])"

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
assert h, f"OpenProcess fail pid={PID}"

psapi = ctypes.WinDLL('psapi')
class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                ("EntryPoint", ctypes.c_void_p)]
NMODS = 1024
mods = (ctypes.c_void_p * NMODS)()
needed = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(needed), 3)
main_mod = mods[0]
mi = MODULEINFO()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(main_mod), ctypes.byref(mi), ctypes.sizeof(MODULEINFO))
BASE = mi.lpBaseOfDll
SIZE = mi.SizeOfImage
print(f"pid={PID} BASE={BASE:#x} image_size={SIZE:#x}")

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b""

# 1) 验证 Usage 串
s = rd(BASE + USAGE_RVA, len(EXPECT))
print("usage string:", "OK" if s == EXPECT else f"MISMATCH {s[:40]!r}")

# 2) 扫 .text lea rip-rel 引用（一次读整个 .text 区，分段防失败）
TEXT_LO, TEXT_HI = 0x1000, 0x44d7000
hits = []
CH = 4 * 1024 * 1024
for off in range(TEXT_LO, TEXT_HI, CH):
    blk = rd(BASE + off, min(CH, TEXT_HI - off))
    if not blk:
        continue
    for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', blk):
        ia = off + m.start()
        disp = struct.unpack_from('<i', blk, m.start() + 3)[0]
        tgt = BASE + ia + 7 + disp
        if tgt == BASE + USAGE_RVA:
            hits.append(ia)
print(f"lea hits -> usage string: {[hex(x) for x in hits]}")

out = {"pid": PID, "base": hex(BASE) if BASE else None, "image_size": hex(SIZE),
       "usage_string_ok": s == EXPECT, "castspellbyid_lea_rvas": [hex(x) for x in hits]}
if hits:
    fn = hits[0]
    lo, hi = fn - 0x100, fn + 0x40
    code = rd(BASE + lo, hi - lo)
    if code:
        md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = False
        lines = []
        for ins in md.disasm(code, BASE + lo):
            lines.append(f"0x{ins.address - BASE:x}: {ins.mnemonic} {ins.op_str}")
            if ins.address >= BASE + fn + 0x30:
                break
        out["disasm_head"] = lines[:40]
json.dump(out, open(r"D:\tdsh\wow\tools\anchors.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "disasm_head"}, indent=1))
if hits:
    print("--- disasm ---")
    print("\n".join(out["disasm_head"]))