import ctypes, ctypes.wintypes as wt, struct, subprocess
from capstone import *
from collections import defaultdict

BASE = 0x7ff778000000
PID = 20812
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True

FUNCS = {
    "index2adr": (0x40a6b10, 0xC2),
    "lua_tolstring": (0x40a9a40, 0xAF),
    "lua_settop": (0x40a9748, 0x6E),
    "lua_callk": (0x40a6d90, 0x100),
    "f_call": (0x40a6ac0, 0x30),
    "lua_pushcclosure": (0x40a69d0, 0xE9),
}

# track which register holds the first param (L) through mov chains
for name, (rva, size) in FUNCS.items():
    print(f"\n{'='*70}\n{name} @ rva {rva:#x}")
    code = rd(BASE + rva, size + 0x20)
    # param register propagation: rcx -> ?
    holder = "rcx"
    accesses = defaultdict(list)  # base_reg+disp -> [ops]
    calls = []
    n = 0
    for ins in md.disasm(code, BASE + rva):
        line = f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}"
        # track L holder
        if ins.mnemonic == "mov" and ins.op_str.startswith(holder + ",") is False:
            pass
        # detect "mov X, rcx" (holder moved)
        if ins.mnemonic == "mov" and ins.op_str.endswith("rcx") and "," in ins.op_str:
            dst = ins.op_str.split(",")[0].strip()
            if dst in ("rbx", "rsi", "rdi", "rbp", "r12", "r13", "r14", "r15"):
                holder = dst
                print(f"  [holder] L now in {dst} @{ins.address-BASE:#x}")
        # detect memory access via holder
        if f"[{holder}" in ins.op_str:
            import re
            m = re.search(r"\[(?:e|r)" + holder[1:] + r"([+-]0x[0-9a-f]+|[+-]\d+)\]", ins.op_str)
            if m:
                disp = int(m.group(1), 16) if m.group(1).startswith("+0x") else int(m.group(1))
                accesses[disp].append((ins.address - BASE, ins.mnemonic, ins.op_str))
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            calls.append((ins.address - BASE, int(ins.op_str, 16) - BASE))
        print(line)
        n += 1
        if ins.mnemonic == "ret" and n > 6:
            break
        if n > 70:
            print("  ...trunc")
            break
    print(f"  -- field accesses via L({holder}):")
    for disp in sorted(accesses):
        ops = accesses[disp]
        kinds = Counter(m for _, m, _ in ops)
        print(f"    +{disp:#06x}: {dict(kinds)}  e.g. {ops[0][2][:60]}")
    print(f"  -- calls: {['rva ' + hex(t) for _, t in calls]}")
