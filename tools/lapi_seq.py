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

# disassemble lapi.c region after index2adr: 0x40a6b45 .. 0x40a7400
start_rva = 0x40a6b45
size = 0x900
code = rd(BASE + start_rva, size)
va = BASE + start_rva

# split into functions at int3 padding / common prologues: track boundaries
funcs = []
cur = []
for ins in md.disasm(code, va):
    if ins.mnemonic == "int3" or (ins.mnemonic == "nop" and ins.size > 4):
        if cur:
            funcs.append(cur); cur = []
        continue
    cur.append(ins)
if cur:
    funcs.append(cur)

print(f"functions found: {len(funcs)}")
names = {
    "gettop": "mov eax, [r+0x28]/sub with ci func (L->top - (L->ci->func+1))",
}
for i, f in enumerate(funcs[:12]):
    first = f[0]
    last = f[-1]
    print(f"\n--- func #{i}: rva {first.address - BASE:#x} .. {last.address - BASE:#x} ({len(f)} ins) ---")
    for ins in f[:22]:
        print(f"{ins.address:#x}  {ins.mnemonic:7s} {ins.op_str}")
    if len(f) > 22:
        print(f"  ... +{len(f)-22} more")
