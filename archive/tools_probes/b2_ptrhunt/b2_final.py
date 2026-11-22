import ctypes, ctypes.wintypes as wt, struct, subprocess
import numpy as np
from capstone import *

pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
print("latest wow pid:", pid)

k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)
psapi = ctypes.WinDLL("psapi")
psapi.EnumProcessModulesEx.restype = wt.BOOL
psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleFileNameExW.restype = wt.DWORD
psapi.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wt.DWORD]
needed = wt.DWORD(0)
psapi.EnumProcessModulesEx(h, None, 0, ctypes.byref(needed), 0x03)
cnt = needed.value // ctypes.sizeof(ctypes.c_void_p)
arr = (ctypes.c_void_p * max(cnt, 1))()
psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(needed), 0x03)
nb = ctypes.create_unicode_buffer(512)
wow_base = None
for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
    psapi.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 512)
    if nb.value.lower().endswith("wow.exe"):
        wow_base = arr[i]
        break
print(f"Wow base: {wow_base:#x}")

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# .rdata range relative to this base (same PE layout: rdata at +0x42be000)
RD_LO = wow_base + 0x42be000
RDSZ = 0x19f8c9e
rdata = rd(RD_LO, RDSZ)
print(f"rdata: {len(rdata)//1048576}MB")

found = {}
for nd in [b"Usage: CastSpellByID", b"CastSpellByID(spellID", b"spellID[, target]",
           b"Usage: RunScript", b"Usage: UnitHealth", b"Usage: CastSpellByName"]:
    i = 0
    while True:
        i = rdata.find(nd, i)
        if i < 0:
            break
        found.setdefault(nd, []).append(RD_LO + i)
        i += 1
for nd, vas in found.items():
    print(f"{nd.decode()}: {[hex(x) for x in vas]}")
    for a in vas[:2]:
        off = a - RD_LO
        ctx = rdata[max(0, off - 0x40):off + 0x80]
        pretty = "".join(chr(c) if 32 <= c < 127 else ("|" if c == 0 else ".") for c in ctx)
        print(f"   ctx: {pretty[:170]}")

# rip-rel scan over .text
TV = wow_base + 0x1000
text = rd(TV, 0x42bcf0c)
print(f".text: {len(text)//1048576}MB")
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)
allhits = {}
for nd, vas in found.items():
    for va in vas:
        for tail in range(0, 3):
            C = va - TV - 4 - tail
            need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
            for k in np.nonzero(u32 == need)[0][:6]:
                off = int(k) * 4
                b3 = text[off - 3:off]
                if len(b3) == 3 and b3[0] in (0x48, 0x4C) and b3[1] in (0x8B, 0x8D) and (b3[2] & 0xC7) == 0x05:
                    allhits.setdefault(nd, []).append((TV + off - wow_base, tail))
print("\nriprel code refs:")
for nd, lst in allhits.items():
    print(f"  {nd.decode()}: {[(hex(x), t) for x, t in lst]}")

md = Cs(CS_ARCH_X86, CS_MODE_64)
seen = set()
for nd, lst in allhits.items():
    for rva, tail in lst[:2]:
        if rva // 0x200 in seen:
            continue
        seen.add(rva // 0x200)
        print(f"\n===== {nd.decode()} ref @rva {rva:#x} =====")
        code = rd(wow_base + rva - 0x60, 0x140)
        n = 0
        for ins in md.disasm(code, wow_base + rva - 0x60):
            note = ""
            if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
                note = f"   -> rva {int(ins.op_str,16)-wow_base:#x}"
            print(f"{ins.address-wow_base:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
            n += 1
            if ins.mnemonic == "ret" and n > 8:
                break
            if n > 38:
                print("  ...")
                break

import json
json.dump({"pid": pid, "base": hex(wow_base), "strings": {nd.decode(): [hex(x) for x in vas] for nd, vas in found.items()},
           "refs": {nd.decode(): [hex(x) for x, t in lst] for nd, lst in allhits.items()}},
          open(r"D:\tdsh\wow\tools\b2_final_result.json", "w"), indent=1)
print("saved b2_final_result.json")
