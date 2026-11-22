import ctypes, ctypes.wintypes as wt, struct
import numpy as np
from capstone import *

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 29112)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# .pdata bounds for function containing 0x40ab5b4
PDVA = BASE + 0x8520000
pd = rd(PDVA, 0x284e80)
fb = fe = None
for off in range(0, len(pd) - 11, 12):
    beg, end, unw = struct.unpack_from("<III", pd, off)
    if beg <= 0x40ab5b4 < end:
        fb, fe = beg, end
        break
print(f"luaD_pcall candidate: rva {fb:#x}..{fe:#x} (size {fe-fb:#x})")

md = Cs(CS_ARCH_X86, CS_MODE_64)
code = rd(BASE + fb, min(fe - fb, 0x200))
n = 0
for ins in md.disasm(code, BASE + fb):
    note = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
    if "0x78]" in ins.op_str:
        note = "   <<< nCcalls"
    print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
    n += 1
    if ins.mnemonic == "ret" and n > 10:
        break
    if n > 55:
        print("  ...")
        break

# callers of this function (E8 scan)
text = rd(BASE + 0x1000, 0x42bcf0c)
TV = BASE + 0x1000
u8 = np.frombuffer(text, dtype=np.uint8)
idxs = np.nonzero(u8 == 0xE8)[0]
callers = []
for pos in idxs:
    if pos + 5 > len(text):
        continue
    disp = struct.unpack_from("<i", text, int(pos) + 1)[0]
    if TV + int(pos) + 5 + disp == BASE + fb:
        callers.append(TV + int(pos) - BASE)
print(f"\ncallers of luaD_pcall({fb:#x}): {[hex(c) for c in callers]}")
