import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np
from collections import Counter

BASE = 0x7ff778000000
GAME_PID = 20812
HEAP_LO, HEAP_HI = 0x1000000, 0x7FFFFFFFFFFF
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, GAME_PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
regions = []
addr = 0
mbi = MBI()
while addr < 0x7FFFFFEFFFF:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and mbi.Protect in (0x04, 0x40):
        regions.append((base, min(mbi.RegionSize, 0x4000000)))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f"{len(regions)} regions {sum(s for _, s in regions)//1048576}MB")

# pass1: collect (X, G) adjacency pairs, no per-candidate validation
t0 = time.time()
pairs = []  # (X, G)
for base, size in regions:
    data = rd(base, size)
    if len(data) < 0x40:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    n = len(u) - 3
    top = u[:n]; bs = u[1:n+1]; G = u[2:n+2]
    ok = ((top >= bs) & (top - bs <= 0x20000) & (bs > HEAP_LO) & (top < HEAP_HI)
          & (G > HEAP_LO) & (G < HEAP_HI))
    ks = np.nonzero(ok)[0]
    for k in ks:
        X = base + int(k) * 8 - 0x28
        if X < HEAP_LO or X % 8:
            continue
        pairs.append((X, int(G[k])))
print(f"pass1 pairs: {len(pairs)} ({time.time()-t0:.0f}s)")

# pass2: cluster by G - real global_State is referenced by exactly 1..few L, but
# the G pointer value itself should appear in a stable heap region. Count G frequency.
gcount = Counter(g for _, g in pairs)
print(f"distinct G values: {len(gcount)}")
# candidates: G validated by counter-pair check, take most frequent Gs first
topGs = [g for g, c in gcount.most_common(30)]
verified = []
for g in topGs:
    gd = rd(g + 0x70, 0x10)
    if len(gd) < 0x10:
        continue
    c1, c2 = struct.unpack_from("<QQ", gd, 0)
    if c1 == 0 and c2 == 0:
        continue
    verified.append((g, c1, c2))
print(f"verified G (counter-pair at +0x70/+0x78): {len(verified)}")
for g, c1, c2 in verified[:10]:
    print(f"  G={g:#x} counters=({c1}, {c2})")

# pass3: L candidates for verified G, then refcount across memory
final = []
for g, c1, c2 in verified[:5]:
    l_list = [X for X, G in pairs if G == g]
    if not l_list:
        continue
    l_arr = np.array(sorted(set(l_list)), dtype=np.uint64)
    refc = Counter()
    for base, size in regions:
        data = rd(base, size)
        if len(data) < 8:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
        us = np.sort(np.unique(u))
        for c in l_arr:
            idx = np.searchsorted(us, c)
            if idx < len(us) and us[idx] == c:
                refc[int(c)] += 1
    best = sorted(refc.items(), key=lambda x: -x[1])[:3]
    for L, rc in best:
        if rc >= 2:
            final.append({"L": hex(L), "G": hex(g), "refs": rc,
                          "g_counters": [c1, c2], "nL_for_G": len(l_list)})
            print(f"  FINAL L={L:#x} G={g:#x} refs={rc} (G has {len(l_list)} L-candidates)")

json.dump(final, open(r"D:\tdsh\wow\tools\l_final2.json", "w"), indent=1)
print("saved l_final2.json")
