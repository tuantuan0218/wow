import ctypes, ctypes.wintypes as wt, struct, sys
from capstone import *
import numpy as np

PID = int(sys.argv[1])
BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value] if ok else b""

# 1) disassemble index2adr (rva 0x40a6b10) to confirm identity
md = Cs(CS_ARCH_X86, CS_MODE_64)
code = rd(BASE + 0x40a6b10, 0x120)
print("===== index2adr (rva 0x40a6b10) =====")
n = 0
for ins in md.disasm(code, BASE + 0x40a6b10):
    print(f"{ins.address:#x}  {ins.mnemonic:7s} {ins.op_str}")
    n += 1
    if ins.mnemonic == "ret" or n > 45:
        break

# 2) scan whole .text for direct CALL rel32 to index2adr (E8 rel32)
TV = BASE + 0x1000
TSZ = 0x42bcf0c
text = rd(TV, TSZ)
print(f"\n.text {len(text)//1048576}MB, scanning CALL rel32 to index2adr...")

IDX = 0x40a6b10
callers = []
# call rel32: E8 disp32; rip = pos+5; target = TV+pos+5+disp
u8 = np.frombuffer(text, dtype=np.uint8)
idxs = np.nonzero(u8 == 0xE8)[0]
print(f"E8 bytes: {len(idxs)}")
for pos in idxs:
    if pos + 5 > len(text):
        continue
    disp = struct.unpack_from("<i", text, int(pos) + 1)[0]
    tgt = TV + int(pos) + 5 + disp
    if tgt == BASE + IDX:
        callers.append(int(pos))
print(f"direct callers of index2adr: {len(callers)}")

# group into functions: find function starts (walk back to prologue is expensive; just cluster within 0x600 gaps)
callers.sort()
clusters = []
for c in callers:
    if clusters and c - clusters[-1][-1] < 0x400:
        clusters[-1].append(c)
    else:
        clusters.append([c])
print(f"distinct caller functions (clusters): {len(clusters)}")
for cl in clusters[:60]:
    lo, hi = cl[0], cl[-1]
    print(f"  func ~rva {TV + lo - BASE:#x} .. {TV + hi - BASE:#x}  ({len(cl)} call sites)")
