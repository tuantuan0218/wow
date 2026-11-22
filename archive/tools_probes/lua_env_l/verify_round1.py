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
out = []

def dis(rva, size, label):
    out.append(f"\n===== {label} rva {rva:#x} =====")
    code = rd(BASE + rva, size)
    n = 0
    for ins in md.disasm(code, BASE + rva):
        note = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
        out.append(f"{ins.address - BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
        n += 1
        if ins.mnemonic == "ret" and n > 4:
            break
        if n > 40:
            out.append("  ...trunc")
            break

# candidate verifications
dis(0x40a97b6, 0x19, "CAND lua_gettop (size 0x19)")
dis(0x40a9748, 0x6e, "CAND lua_settop (size 0x6e)")
dis(0x40a7820, 0x15, "CAND lua_type (size 0x15)")
# lapi tail functions - hunt for lua_pcallk/lua_callk
for rva, size in [(0x40a9af0,0x62),(0x40a9b60,0xb8),(0x40a9c20,0x48),(0x40a9c70,0x60),
                  (0x40a9cd0,0x8e),(0x40a9d90,0x28),(0x40a9dd0,0x23),(0x40a9df3,0xca),
                  (0x40a9ed0,0xb5),(0x40a9f90,0x7c),(0x40aa010,0x146),(0x40aa160,0xf1),
                  (0x40aa260,0x4e),(0x40aa2b0,0xf3),(0x40aa3dc,0xe3),(0x40aa4f0,0x18e)]:
    dis(rva, size, f"tail fn")

open(r"D:\tdsh\wow\tools\round1_disasm.txt", "w", encoding="utf-8").write("\n".join(out))
print(f"written {len(out)} lines")
