import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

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

CH = 0x1000  # 4KB chunks

def block_hashes():
    """return dict chunk_base -> md5-like hash (use sum + head bytes for speed)"""
    out = {}
    for base, size in regions:
        data = rd(base, size)
        if len(data) < CH:
            continue
        n = len(data) // CH * CH
        arr = np.frombuffer(data[:n], dtype=np.uint64)
        arr = arr.reshape(-1, CH // 8)
        # per-chunk sum (fast fingerprint)
        sums = arr.sum(axis=1, dtype=np.uint64)
        for i, s in enumerate(sums):
            out[base + i * CH] = int(s)
    return out

t0 = time.time()
H1 = block_hashes()
print(f"snap1: {len(H1)} chunks ({time.time()-t0:.0f}s)")
time.sleep(1.0)
H2 = block_hashes()
time.sleep(1.0)
H3 = block_hashes()
print(f"snap3 done ({time.time()-t0:.0f}s)")

# chunks that changed in BOTH intervals = active writes
c12 = set(a for a in H1 if H2.get(a) != H1.get(a))
c23 = set(a for a in H2 if H3.get(a) != H2.get(a))
both = c12 & c23
print(f"changed c12={len(c12)} c23={len(c23)} both={len(both)}")

# cluster adjacent changed chunks (stacks = contiguous active writes)
both_sorted = sorted(both)
clusters = []
for a in both_sorted:
    if clusters and a - clusters[-1][-1] <= 0x2000:
        clusters[-1].append(a)
    else:
        clusters.append([a])
big = [(c[0], c[-1] - c[0] + CH) for c in clusters if len(c) >= 4]
big.sort(key=lambda x: -x[1])
print(f"active write clusters (>=4 chunks): {len(big)}")
for lo, span in big[:12]:
    print(f"  cluster {lo:#x} span={span:#x}")

# scan active clusters for L (relaxed criteria + G counter-pair validation)
def looks_like_L(v, cache):
    if not (HEAP_LO <= v <= HEAP_HI):
        return False
    if v in cache:
        return cache[v]
    ok = False
    d = rd(v, 0x48)
    if len(d) >= 0x48:
        top, base, lG, ci = struct.unpack_from("<QQQQ", d, 0x28)
        if (HEAP_LO <= base <= HEAP_HI and HEAP_LO <= top <= HEAP_HI and base <= top
                and HEAP_LO <= lG <= HEAP_HI and HEAP_LO <= ci <= HEAP_HI and lG != v):
            gd = rd(lG + 0x70, 0x10)
            if len(gd) >= 0x10:
                c1, c2 = struct.unpack_from("<QQ", gd, 0)
                if not (c1 == 0 and c2 == 0):
                    ok = True
    cache[v] = ok
    return ok

lstate_hits = {}
cache = {}
for lo, span in big[:10]:
    data = rd(lo, min(span + 0x1000, 0x100000))
    if not data:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    for j, v in enumerate(u):
        v = int(v)
        if looks_like_L(v, cache):
            lstate_hits.setdefault(v, []).append((lo, int(j) * 8))

print(f"\nL found in active stacks: {len(lstate_hits)}")
for v, locs in lstate_hits.items():
    d = rd(v, 0x48)
    if len(d) >= 0x48:
        top, base, lG, ci = struct.unpack_from("<QQQQ", d, 0x28)
        print(f"  L={v:#x} top={top:#x} base={base:#x} G={lG:#x} ci={ci:#x} locs={[(hex(a), hex(o)) for a, o in locs[:2]]}")

if lstate_hits:
    json.dump({hex(v): [[hex(a), hex(o)] for a, o in locs] for v, locs in lstate_hits.items()},
              open(r"D:\tdsh\wow\tools\active_stack_l.json", "w"), indent=1)
    print("saved active_stack_l.json")
