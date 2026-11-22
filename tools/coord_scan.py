import ctypes, struct
import ctypes.wintypes as wt
import numpy as np

BASE = 0x7ff778000000
RD_LO, RD_HI = BASE + 0x42be000, BASE + 0x42be000 + 0x19f8c9e
TX_LO, TX_HI = BASE + 0x1000, BASE + 0x1000 + 0x42bcf0c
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
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

def coord_candidates(d):
    """find (x,y,z) float triples: 0<|x|,|y|<100000, -2000<z<20000, all finite, stride 4"""
    out = []
    n = len(d) // 4
    if n < 3:
        return out
    f = np.frombuffer(d[:n * 4], dtype=np.float32)
    for off in (0, 4, 8, 12, 16, 20, 24):  # base offsets within object
        seg = f[off // 4:]
        if len(seg) < 3:
            continue
        x, y, z = seg[0], seg[1], seg[2]
        if (0.1 < abs(x) < 100000 and 0.1 < abs(y) < 100000 and -2000 < z < 20000
                and np.isfinite(x) and np.isfinite(y) and np.isfinite(z)
                and x == x and z == z):
            # walking stride check: x,y adjacent (stride 4) or spread (8)
            out.append((off, float(x), float(y), float(z)))
    return out

# collect single-instance vtable objects (from previous logic)
vt_ref = {}
obj_locs = {}
for base, size in regions:
    data = rd(base, size)
    if len(data) < 0x100:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    idxs = np.nonzero((u >= RD_LO) & (u < RD_HI))[0]
    for k in idxs:
        vt = int(u[k])
        vt_ref[vt] = vt_ref.get(vt, 0) + 1
        obj_locs.setdefault(vt, []).append(base + int(k) * 8)

single = []
for vt, cnt in vt_ref.items():
    if cnt != 1:
        continue
    t = rd(vt, 0x40)
    if len(t) < 0x40:
        continue
    ptrs = struct.unpack_from("<8Q", t, 0)
    if all(TX_LO <= p < TX_HI for p in ptrs[:6]):
        single.append((vt, obj_locs[vt][0]))
print(f"single-instance objects: {len(single)}")

hits = []
for vt, oa in single:
    d = rd(oa, 0x300)
    for off, x, y, z in coord_candidates(d):
        hits.append((oa, vt, off, x, y, z))

print(f"coordinate-fingerprint hits: {len(hits)}")
for oa, vt, off, x, y, z in hits[:30]:
    print(f"  obj {oa:#x} vt {vt:#x} +{off:#x}: x={x:.2f} y={y:.2f} z={z:.2f}")
