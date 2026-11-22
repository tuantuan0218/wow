import ctypes, ctypes.wintypes as wt, struct, time, json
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
    if mbi.State == 0x1000 and mbi.Protect in (0x04, 0x40, 0x404):
        regions.append((base, min(mbi.RegionSize, 0x4000000)))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f"{len(regions)} regions {sum(s for _, s in regions)//1048576}MB")

WORLD_MIN, WORLD_MAX = -17100.0, 17100.0

def world_ok(x, y, z):
    return (WORLD_MIN <= x <= WORLD_MAX and WORLD_MIN <= y <= WORLD_MAX
            and -3000 <= z <= 3000 and x == x and y == y and z == z)

def snapshot_f32():
    """returns dict region_idx -> (base, f32 array)"""
    out = {}
    for i, (base, size) in enumerate(regions):
        data = rd(base, size)
        if len(data) < 0x40:
            continue
        out[i] = (base, np.frombuffer(data, dtype=np.float32))
    return out

t0 = time.time()
A = snapshot_f32()
print(f"snap A: {time.time()-t0:.1f}s")
time.sleep(3.0)
t0 = time.time()
B = snapshot_f32()
print(f"snap B: {time.time()-t0:.1f}s")

# diff: same region, same offset; (x,y) moved 0.1..60 units, z stable
movers = []  # (byte_addr, x1,y1,z1, x2,y2,z2)
for i in A:
    if i not in B:
        continue
    baseA, fa = A[i]
    baseB, fb = B[i]
    if len(fa) != len(fb):
        continue
    # vectorized: dx = fb - fa pairwise over stride-4 pairs
    n = min(len(fa), len(fb)) - 1
    x1 = fa[:n]; y1 = fa[1:n+1]; z1 = fa[2:n+2] if n > 2 else fa[:0]
    x2 = fb[:n]; y2 = fb[1:n+1]
    wA = (x1 > WORLD_MIN) & (x1 < WORLD_MAX) & (y1 > WORLD_MIN) & (y1 < WORLD_MAX)
    wB = (x2 > WORLD_MIN) & (x2 < WORLD_MAX) & (y2 > WORLD_MIN) & (y2 < WORLD_MAX)
    dx = x2 - x1; dy = y2 - y1
    dist2 = dx*dx + dy*dy
    moved = wA & wB & (dist2 > 0.01) & (dist2 < 3600) & (np.abs(dx) < 60) & (np.abs(dy) < 60)
    for k in np.nonzero(moved)[0][:80]:
        byte_addr = baseA + int(k) * 4
        movers.append((byte_addr, float(x1[k]), float(y1[k]), float(x2[k]), float(y2[k])))
print(f"moving (x,y) pairs: {len(movers)}")

# dedupe by address, backtrace object head (vtable within 0x2000 before)
seen = {}
for addr_, x1, y1, x2, y2 in movers[:400]:
    seen.setdefault(addr_ >> 6, (addr_, x1, y1, x2, y2))  # dedupe 64B granularity

obj_heads = {}
for key, (addr_, x1, y1, x2, y2) in list(seen.items())[:150]:
    back = rd(addr_ - 0x2000, 0x2000)
    if len(back) < 8:
        continue
    u = struct.unpack_from(f"<{len(back)//8}Q", back, 0)
    for j in range(len(u) - 1, -1, -1):
        v = u[j]
        if RD_LO <= v < RD_HI:
            t = rd(v, 0x40)
            if len(t) >= 0x30:
                ptrs = struct.unpack_from("<6Q", t, 0)
                if all(TX_LO <= p < TX_HI for p in ptrs):
                    obj_addr = addr_ - 0x2000 + j * 8
                    obj_heads.setdefault(v, []).append((obj_addr, addr_, x1, y1, x2, y2))
                    break

print(f"\ndistinct mover vtables: {len(obj_heads)}")
for vt, lst in sorted(obj_heads.items(), key=lambda x: -len(x[1]))[:8]:
    print(f"\nvt {vt:#x} movers={len(lst)}")
    for obj_addr, slot, x1, y1, x2, y2 in lst[:4]:
        d = rd(obj_addr, 0x100)
        if len(d) < 0x100:
            continue
        u64 = struct.unpack_from("<32Q", d, 0)
        guid_like = [(0x1000 + 0x100 - 0x100 + j * 8 if False else j * 8, hex(v))
                     for j, v in enumerate(u64) if 0x0100000000000000 <= v < 0x0300000000000000]
        print(f"  obj {obj_addr:#x} mover_slot {slot:#x} move ({x1:.1f},{y1:.1f})->({x2:.1f},{y2:.1f})")
        if guid_like:
            print(f"    guid-like fields: {guid_like}")
