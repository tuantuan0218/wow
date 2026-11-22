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
ANCHOR = 0x6b1d34  # disp site for lua_panic string
RT_TEXT = BASE + 0x1000

start = ANCHOR - 0x120
size = 0x260
buf = ctypes.create_string_buffer(size)
got = ctypes.c_size_t(0)
ok = k32.ReadProcessMemory(h, ctypes.c_void_p(RT_TEXT + start), buf, size, ctypes.byref(got))
print(f"read ok={ok} got={got.value:#x}")

md = Cs(CS_ARCH_X86, CS_MODE_64)
code = buf.raw[:got.value]
# linear disasm from a few instructions back; find instruction boundaries by scanning
n = 0
for ins in md.disasm(code, RT_TEXT + start):
    marker = ""
    if abs(ins.address - (RT_TEXT + ANCHOR)) < 0x10:
        marker = "   <<< near lua_panic ref"
    print(f"{ins.address:#x}  {ins.mnemonic:8s} {ins.op_str}{marker}")
    n += 1
    if n > 90:
        break
