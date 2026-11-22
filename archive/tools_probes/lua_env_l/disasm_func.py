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
md.detail = True

def disasm_func(rva, max_ins=120, label=""):
    va = BASE + rva
    print(f"\n===== {label} va {va:#x} rva {rva:#x} =====")
    code = rd(va, max_ins * 8 + 64)
    n = 0
    for ins in md.disasm(code, va):
        note = ""
        if ins.mnemonic == "call":
            try:
                tgt = int(ins.op_str, 16)
                note = f"   CALL -> rva {tgt - BASE:#x}"
            except ValueError:
                note = f"   CALL -> {ins.op_str}"
        if ins.mnemonic.startswith("j") and ins.op_str.startswith("0x"):
            try:
                tgt = int(ins.op_str, 16)
                d = tgt - ins.address
                if d > 0x200 or d < -0x200:
                    note = f"   jmp far -> rva {tgt - BASE:#x}"
            except ValueError:
                pass
        print(f"{ins.address:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
        n += 1
        if ins.mnemonic == "ret" and n > 8:
            break
        if n >= max_ins:
            break

# candidate lua_pcallk at rva 0x40a9a40 (called from panic wrapper with edx=-1)
disasm_func(0x40a9a40, 150, "CANDIDATE A (called from panic wrapper, edx=-1)")
