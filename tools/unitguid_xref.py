import ctypes, ctypes.wintypes as wt, struct, subprocess
import numpy as np
from capstone import *

BASE = 0x7ff778000000
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process -Name Wow).Id"],
                         capture_output=True, text=True).stdout.strip())
print("pid:", pid)
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, pid)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# string VAs (rva -> runtime VA)
anchors = [0x54a7871, 0x54a78d0, 0x5501658, 0x550167e]
rdata = rd(BASE + 0x42be000, 0x19f8c9e)
for a in anchors:
    off = a - 0x42be000
    print(f"str @rva {a:#x}: {rdata[off:off+40].split(chr(0).encode())[0]}")

text = rd(BASE + 0x1000, 0x42bcf0c)
TV = BASE + 0x1000
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)

hits = {}
for a in anchors:
    sv = BASE + a
    for tail in range(0, 3):
        C = sv - TV - 4 - tail
        need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
        for k in np.nonzero(u32 == need)[0][:8]:
            off = int(k) * 4
            b3 = text[off-3:off]
            if len(b3) == 3 and b3[0] in (0x48, 0x4C) and b3[1] in (0x8B, 0x8D) and (b3[2] & 0xC7) == 0x05:
                hits.setdefault(a, []).append((0x1000 + off, tail))
for a, lst in hits.items():
    print(f"\nstr rva {a:#x} refs: {['rva ' + hex(x) for x, t in lst]}")

# disassemble first ref sites
md = Cs(CS_ARCH_X86, CS_MODE_64)
for a, lst in hits.items():
    for rva, tail in lst[:2]:
        print(f"\n===== context rva {rva:#x} =====")
        code = rd(BASE + rva - 0x30, 0x80)
        n = 0
        for ins in md.disasm(code, BASE + rva - 0x30):
            note = ""
            if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
                note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
            print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
            n += 1
            if n > 22:
                break
