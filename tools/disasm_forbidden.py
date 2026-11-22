import ctypes, ctypes.wintypes as wt, sys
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

# FORBIDDEN reference cluster
for rva in (0x17c7f20, 0x17c80a0, 0x17c8220):
    print(f"\n===== function region around rva {rva:#x} =====")
    start = rva - 0x90
    code = rd(BASE + 0x1000 + start, 0x180)
    n = 0
    for ins in md.disasm(code, BASE + 0x1000 + start):
        mark = "  <<<" if abs(ins.address - (BASE + 0x1000 + rva)) < 0x10 else ""
        print(f"{ins.address:#x}  {ins.mnemonic:7s} {ins.op_str}{mark}")
        n += 1
        if n > 40:
            break

# what is string at rva 0x42df29a?
s = rd(BASE + 0x42df29a, 64)
print("\nstr @0x42df29a:", s.split(b"\0")[0])

# caller function at rva 0x40aa388
print(f"\n===== function around rva 0x40aa388 =====")
start = 0x40aa388 - 0x60
code = rd(BASE + 0x1000 + start, 0x140)
n = 0
for ins in md.disasm(code, BASE + 0x1000 + start):
    mark = "  <<<" if abs(ins.address - (BASE + 0x1000 + 0x40aa388)) < 0x10 else ""
    print(f"{ins.address:#x}  {ins.mnemonic:7s} {ins.op_str}{mark}")
    n += 1
    if n > 36:
        break
