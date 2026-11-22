import ctypes, ctypes.wintypes as wt, struct, sys
from capstone import *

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

md = Cs(CS_ARCH_X86, CS_MODE_64)

# .pdata rva 0x8520000, entries of 12 bytes
PDVA = BASE + 0x8520000
PDSZ = 0x284e80
pd = rd(PDVA, PDSZ)
print(f".pdata read: {len(pd)//1024}KB -> {len(pd)//12} runtime functions")

LO, HI = 0x40a6000, 0x40aa400
funcs = []
for off in range(0, len(pd) - 11, 12):
    beg, end, unw = struct.unpack_from("<III", pd, off)
    if LO <= beg <= HI:
        funcs.append((beg, end))
funcs.sort()
print(f"functions in [{LO:#x},{HI:#x}): {len(funcs)}")
for beg, end in funcs:
    print(f"  func rva {beg:#x} .. {end:#x}  size={end-beg:#x}")
