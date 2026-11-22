import ctypes, ctypes.wintypes as wt, struct, subprocess
from capstone import *
from collections import Counter

BASE = 0x7ff7c5a80000
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True

def disasm_func(rva, size, label):
    print(f"\n{'='*70}\n{label} @ rva {rva:#x} (size {size:#x})")
    code = rd(BASE + rva, size)
    holder = "rcx"
    accesses = {}
    n = 0
    for ins in md.disasm(code, BASE + rva):
        line = f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}"
        if ins.mnemonic == "mov" and ins.op_str.endswith("rcx"):
            dst = ins.op_str.split(",")[0].strip()
            if dst in ("rbx", "rsi", "rdi", "rbp", "r12", "r13", "r14", "r15"):
                holder = dst
                line += f"   [L-holder -> {dst}]"
        if f"[{holder}" in ins.op_str:
            import re
            m = re.search(r"\[" + holder + r"([+-]0x[0-9a-f]+|[+-]\d+)\]", ins.op_str)
            if m:
                d = int(m.group(1), 16) if m.group(1).startswith("+0x") else int(m.group(1))
                accesses[d].append(ins.mnemonic + " " + ins.op_str[:50])
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            line += f"   -> rva {int(ins.op_str,16)-BASE:#x}"
        print(line)
        n += 1
        if ins.mnemonic == "ret" and n > 10:
            break
        if n > 90:
            print("  ...trunc")
            break
    print(f"  -- L({holder}) field accesses:")
    for d in sorted(accesses):
        print(f"    +{d:#06x}: {len(accesses[d])}x  e.g. {accesses[d][0][:60]}")
    return accesses

# RunScript_C full function (head at 0x13a74f8)
a1 = disasm_func(0x13a74f8, 0x160, "RunScript_C")
# core handler
a2 = disasm_func(0x90c500, 0x140, "core handler 0x90c500")
