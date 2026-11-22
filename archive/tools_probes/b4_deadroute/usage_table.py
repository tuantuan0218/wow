import ctypes, ctypes.wintypes as wt, struct, subprocess
import numpy as np
BASE = 0x7ff7c5a80000
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)
print("pid:", pid)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
print(f"rdata {len(rdata)//1048576}MB")

# find all "Usage: " occurrences
pat = b"Usage: "
locs = []
i = 0
while True:
    i = rdata.find(pat, i)
    if i < 0:
        break
    locs.append(0x42be000 + i)
    i += 1
print(f"Usage: occurrences: {len(locs)}")

# cluster by proximity (table regions)
locs.sort()
clusters = []
for a in locs:
    if clusters and a - clusters[-1][-1] <= 0x1000:
        clusters[-1].append(a)
    else:
        clusters.append([a])
print(f"clusters: {len(clusters)}")
for c in clusters[:15]:
    lo, hi = c[0], c[-1]
    span = hi - lo
    # sample first usage string
    off = c[0] - 0x42be000
    sample = rdata[off:off + 60].split(b"\x00")[0]
    print(f"  cluster {lo:#x}..{hi:#x} ({len(c)} usages, span {span:#x}): {sample.decode(errors='replace')[:50]}")

# the biggest clusters = API doc tables. Find rip-rel refs to a few entries in the biggest cluster
big = max(clusters, key=lambda c: len(c))
print(f"\nbiggest cluster: {big[0]:#x}..{big[-1]:#x} ({len(big)} entries)")
text = rd(BASE + 0x1000, 0x42bcf0c)
TV = BASE + 0x1000
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)
ref_hits = {}
sample_addrs = big[::max(1, len(big) // 12)][:12]
for va in sample_addrs:
    for tail in range(0, 3):
        C = va - TV - 4 - tail
        need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
        for k in np.nonzero(u32 == need)[0][:4]:
            off = int(k) * 4
            b3 = text[off - 3:off]
            if len(b3) == 3 and b3[0] in (0x48, 0x4C) and b3[1] in (0x8B, 0x8D) and (b3[2] & 0xC7) == 0x05:
                ref_hits.setdefault(va, []).append(TV + off - BASE)
print(f"\nriprel refs to sampled Usage strings:")
for va, lst in ref_hits.items():
    print(f"  {va:#x}: {['rva ' + hex(x) for x in lst]}")
