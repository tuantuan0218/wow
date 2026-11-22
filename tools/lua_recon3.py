import struct
import numpy as np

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
    "framexml_slot": 0x1442e13f0,
    "forbidden_0": 0x1442e6a1c,
}

# .text section
text_va, text_vsz, text_ra, text_rsz = secs[0]
text = data[text_ra:text_ra+text_rsz]
N = len(text)
print(f".text: {N//1048576} MB")

u32 = np.frombuffer(text[:N - (N % 4)], dtype=np.uint32)
n4 = len(u32)

hits = {}
for lbl, sv in STRS.items():
    # any rip-relative instruction whose disp field sits at byte offset j,
    # with 0..4 trailing bytes after disp:
    #   target = IMG + text_va + j + 4 + tail + disp32  =>  disp32 = C - j
    for tail in range(0, 5):
        C = sv - IMG - text_va - 4 - tail
        jj = np.arange(n4, dtype=np.uint64)
        need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
        eq = (u32 == need)
        for j in np.nonzero(eq)[0][:20]:
            hits.setdefault(lbl, []).append((int(j) * 4, int(tail)))

for lbl, lst in hits.items():
    print(f"\n[{lbl}] candidate disp sites: {len(lst)}")
    for j, tail in lst[:12]:
        print(f"  text_off={j:#x} va={IMG+text_va+j:#x} tail={tail}")
