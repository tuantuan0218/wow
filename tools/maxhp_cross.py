import ctypes, ctypes.wintypes as wt, struct, json, time
import numpy as np

BASE = 0x7ff778000000
MAXHP = 1545
HP_OLD = 1523
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 29112)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

addrs = [int(a, 16) for a in json.load(open(r"D:\tdsh\wow\tools\hp_scan1.json"))["addrs"]]
print(f"crossing {len(addrs)} hp-baseline addresses with stable maxHp={MAXHP} neighbor...")

# batch: group by 64KB window for bulk reads
pairs = []
W = 0x1000
buckets = {}
for a in addrs:
    buckets.setdefault(a // W * W, []).append(a)

t0 = time.time()
for wbase, alist in buckets.items():
    lo = wbase - 0x80
    data = rd(lo, W + 0x100)
    if len(data) < 0x100:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 4)], dtype=np.uint32)
    for a in alist:
        # offsets of 1545 within [-0x40, +0x40] relative to a
        base_off = a - lo
        lo_off = max(0, base_off - 0x40)
        hi_off = min(len(u), base_off // 4 + 0x40 // 4 + 1)
        seg = u[lo_off:hi_off]
        for j in np.nonzero(seg == MAXHP)[0]:
            maddr = lo + (lo_off + int(j)) * 4
            if abs(maddr - a) >= 4:  # not the same slot (hp now==1545 too since full)
                pairs.append((a, maddr, maddr - a))
print(f"maxHp-neighborhood pairs: {len(pairs)} ({time.time()-t0:.1f}s)")

# cluster by pair offset
from collections import Counter
offs = Counter(p[2] for p in pairs)
print("pair offsets:", offs.most_common(10))

# unique pair addresses (dedupe chains: a->m->m...)
uniq = {}
for a, m, d in pairs:
    uniq.setdefault(a, m)

# for each unique hp candidate: read current value + check stability, and backtrace object head
RD_LO, RD_HI = BASE + 0x42be000, BASE + 0x42be000 + 0x19f8c9e
TX_LO, TX_HI = BASE + 0x1000, BASE + 0x1000 + 0x42bcf0c

def backtrace_obj(addr_):
    back = rd(addr_ - 0x2000, 0x2000)
    if len(back) < 8:
        return None
    u = np.frombuffer(back, dtype=np.uint64)
    for j in range(len(u) - 1, -1, -1):
        v = int(u[j])
        if RD_LO <= v < RD_HI:
            t = rd(v, 0x40)
            if len(t) >= 0x30:
                ptrs = struct.unpack_from("<6Q", t, 0)
                if all(TX_LO <= p < TX_HI for p in ptrs):
                    return (addr_ - 0x2000 + j * 8, v, addr_ - (addr_ - 0x2000 + j * 8))
    return None

print(f"\nchecking {len(uniq)} hp candidates (current value + object backtrace)...")
results = []
for a, m in list(uniq.items())[:400]:
    d1 = rd(a, 4); d2 = rd(m, 4)
    v1 = struct.unpack("<I", d1)[0] if len(d1) == 4 else -1
    v2 = struct.unpack("<I", d2)[0] if len(d2) == 4 else -1
    bt = backtrace_obj(a) or backtrace_obj(m)
    if bt and 0 < v1 <= 20000:
        results.append((a, m, v1, v2, bt))

print(f"with object backtrace: {len(results)}")
for a, m, v1, v2, (oa, vt, dist) in results[:15]:
    print(f"  hp {a:#x}={v1}  maxHp {m:#x}={v2}  (gap)  obj {oa:#x} vt={vt:#x} dist={dist:#x}")

json.dump([[hex(a), hex(m), hex(oa), hex(vt), dist] for a, m, v1, v2, (oa, vt, dist) in results],
          open(r"D:\tdsh\wow\tools\maxhp_cross.json", "w"), indent=1)
print("saved maxhp_cross.json")
