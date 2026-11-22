import struct
from capstone import *

PATH = r"D:\World of Warcraft\_forever_\Wow.exe"
data = open(PATH, "rb").read()
IMG = 0x140000000

e = struct.unpack_from("<I", data, 0x3C)[0]
opt = e + 24
optsize = struct.unpack_from("<H", data, e+20)[0]
nsec = struct.unpack_from("<H", data, e+6)[0]
secs = []
for i in range(nsec):
    o = opt + optsize + i*40
    vsz, va, rsz, ra = struct.unpack_from("<IIII", data, o+8)
    secs.append((va, vsz, ra, rsz))

def rva2off(rva):
    for va, vsz, ra, rsz in secs:
        if va <= rva < va + max(vsz, rsz, 1):
            return ra + (rva - va)
    return None
def off2rva(off):
    for va, vsz, ra, rsz in secs:
        if ra <= off < ra + max(rsz, 1):
            return va + (off - ra)
    return None
def off2va(off):
    r = off2rva(off)
    return IMG + r if r is not None else None

STRS = {
    "lua_panic": 0x1454093fc,
    "lua_version": 0x144a8c017,
    "framexml_0": 0x1442e1488,
    "forbidden_0": 0x1442e6a1c,
}

# step 1: find 8-byte pointer slots holding these VAs (data tables)
ptr_slots = {}
for lbl, va in STRS.items():
    pat = struct.pack("<Q", va)
    i = 0
    while True:
        i = data.find(pat, i)
        if i < 0:
            break
        sv = off2va(i)
        if sv:
            ptr_slots.setdefault(lbl, []).append(sv)
        i += 1
for k, v in ptr_slots.items():
    print(f"ptr slots [{k}]: {[hex(x) for x in v[:8]]}")

# step 2: scan .text for rip-relative lea/mov referencing slots or strings directly
tset = set()
for v in ptr_slots.values():
    tset.update(v)
tset.update(STRS.values())

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

hits = []
for va, vsz, ra, rsz in secs:
    if vsz > 0x5000000:
        continue  # skip .data huge
    code = data[ra:ra+rsz]
    L = len(code)
    j = 0
    while j < L - 7:
        if code[j] in (0x48, 0x4C) and code[j+1] in (0x8B, 0x8D) and (code[j+2] & 0xC7) == 0x05:
            disp = struct.unpack_from("<i", code, j+3)[0]
            rip = IMG + va + j + 7
            t = rip + disp
            if t in tset:
                hits.append((IMG + va + j, t))
        j += 1

print(f"\ncode xrefs: {len(hits)}")
for src, dst in hits[:40]:
    lbl = None
    for k, v in ptr_slots.items():
        if dst in v:
            lbl = f"slot[{k}]"
    if lbl is None:
        for k, v in STRS.items():
            if dst == v:
                lbl = f"str[{k}]"
    print(f"  code {src:#x} -> {lbl or hex(dst)} ({dst:#x})")
