import ctypes, ctypes.wintypes as wt, struct, sys
from capstone import *
from collections import Counter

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

PDVA = BASE + 0x8520000
PDSZ = 0x284e80
pd = rd(PDVA, PDSZ)
LO, HI = 0x40a6000, 0x40aa800
funcs = []
for off in range(0, len(pd) - 11, 12):
    beg, end, unw = struct.unpack_from("<III", pd, off)
    if LO <= beg <= HI:
        funcs.append((beg, end))
funcs.sort()

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True

IDX2ADR = 0x40a6b10
report = []
for beg, end in funcs:
    code = rd(BASE + beg, end - beg)
    ins_list = list(md.disasm(code, BASE + beg))
    if not ins_list:
        continue
    calls = []
    offs = Counter()
    imms = Counter()
    mnemonics = Counter()
    for ins in ins_list:
        mnemonics[ins.mnemonic] += 1
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            calls.append(int(ins.op_str, 16) - BASE)
        if "ptr [r" in ins.op_str or "ptr [e" in ins.op_str:
            for m in __import__("re").findall(r"\[(?:r|e)[a-z0-9]+ [+-] (?:0x[0-9a-f]+|\d+)\]", ins.op_str):
                offs[m] += 1
        for m in __import__("re").findall(r", (0x[0-9a-f]+|\-?\d+)$", ins.op_str):
            imms[m] += 1
    sig = {
        "beg": beg, "end": end, "size": end - beg,
        "ncall": len(calls), "calls": sorted(set(calls)),
        "idx2adr": IDX2ADR in calls,
        "offs": offs.most_common(6),
        "imms": imms.most_common(6),
    }
    report.append(sig)

# heuristic naming based on Lua 5.1 lapi.c knowledge
def name_of(s):
    o = dict(s["offs"])
    key_offs = " ".join(k for k, _ in s["offs"])
    if s["size"] == 0xC2 and s["idx2adr"]:
        return "index2adr(confirmed)"
    if s["beg"] == 0x40a9a40:
        return "lua_tolstring(confirmed)"
    # lua_gettop: tiny, reads [rcx+0x28] top and ci->func
    if s["size"] < 0x30 and "0x28" in key_offs and s["ncall"] == 0:
        return "lua_gettop?"
    # lua_settop: writes [rcx+0x28], loops/sets nil
    if "0x28" in key_offs and any("0x30" in k for k in o):
        if s["size"] < 0x80:
            return "lua_settop?/pushvalue?"
    # lua_type: idx2adr + read tt at +8
    if s["idx2adr"] and s["size"] < 0x40 and any("+ 8]" in k for k in o):
        return "lua_type?"
    return ""

out = []
for s in report:
    nm = name_of(s)
    line = f"rva {s['beg']:#x} size={s['size']:#x} calls={s['ncall']} idx2adr={'Y' if s['idx2adr'] else 'N'}"
    if s["offs"]:
        line += " | " + " ".join(f"{k}:{c}" for k, c in s["offs"][:4])
    if nm:
        line = f"[{nm}] " + line
    out.append(line)
print("\n".join(out))

import json
with open(r"D:\tdsh\wow\tools\lapi_map.json", "w") as f:
    json.dump(report, f, indent=1)
print("\nsaved lapi_map.json")
