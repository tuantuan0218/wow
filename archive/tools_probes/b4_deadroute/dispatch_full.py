import ctypes, ctypes.wintypes as wt, struct, subprocess
from capstone import *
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
PDVA = BASE + 0x8520000
pd = rd(PDVA, 0x284e80)

def func_bounds(rva):
    for off in range(0, len(pd) - 11, 12):
        beg, end, unw = struct.unpack_from("<III", pd, off)
        if beg <= rva < end:
            return (beg, end)
    return None

for target, label in [(0x90c500, "cmd dispatcher"), (0x42c05a0, "query fn")]:
    b = func_bounds(target)
    if not b:
        print(f"{label} {target:#x}: no .pdata entry")
        continue
    beg, end = b
    print(f"\n===== {label} rva {beg:#x}..{end:#x} (size {end-beg:#x}) =====")
    code = rd(BASE + beg, end - beg)
    n = 0
    for ins in md.disasm(code, BASE + beg):
        note = ""
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16) - BASE
            note = f"   -> rva {t:#x}"
        print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
        n += 1
        if n > 120:
            print("  ...trunc")
            break
