import ctypes, ctypes.wintypes as wt, struct, subprocess
import numpy as np
from capstone import *

pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
print("latest wow pid:", pid)

BASE = 0x7ff778000000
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

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
print(f"rdata {len(rdata)//1048576}MB")
found = {}
for nd in [b"Usage: CastSpellByID", b"CastSpellByID(spellID", b"spellID[, target]",
           b"Usage: RunScript", b"Usage: UnitHealth"]:
    i = 0
    while True:
        i = rdata.find(nd, i)
        if i < 0:
            break
        found.setdefault(nd, []).append(0x42be000 + i)
        i += 1
for nd, vas in found.items():
    print(f"{nd.decode()}: {[hex(x) for x in vas]}")

text = rd(BASE + 0x1000, 0x42bcf0c)
TV = BASE + 0x1000
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)
allhits = {}
for nd, vas in found.items():
    for va in vas:
        for tail in range(0, 3):
            C = BASE + va - TV - 4 - tail
            need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
            for k in np.nonzero(u32 == need)[0][:6]:
                off = int(k) * 4
                b3 = text[off - 3:off]
                if len(b3) == 3 and b3[0] in (0x48, 0x4C) and b3[1] in (0x8B, 0x8D) and (b3[2] & 0xC7) == 0x05:
                    allhits.setdefault(nd, []).append((0x1000 + off, tail))
print("riprel code refs:")
for nd, lst in allhits.items():
    print(f"  {nd.decode()}: {[(hex(x), t) for x, t in lst]}")

md = Cs(CS_ARCH_X86, CS_MODE_64)
seen = set()
for nd, lst in allhits.items():
    for rva, tail in lst[:2]:
        if rva // 0x200 in seen:
            continue
        seen.add(rva // 0x200)
        print(f"===== {nd.decode()} ref @rva {rva:#x} =====")
        code = rd(BASE + rva - 0x60, 0x140)
        n = 0
        for ins in md.disasm(code, BASE + rva - 0x60):
            note = ""
            if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
                note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
            print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
            n += 1
            if ins.mnemonic == "ret" and n > 8:
                break
            if n > 38:
                print("  ...")
                break
