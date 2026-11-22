import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 20812)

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

def snap_addrs(lo=100, hi=8000):
    """return set of addresses whose u32 value in [lo,hi]"""
    out = set()
    for base, size in regions:
        data = rd(base, size)
        if len(data) < 4:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 4)], dtype=np.uint32)
        ks = np.nonzero((u >= lo) & (u <= hi))[0]
        for k in ks:
            out.add(base + int(k) * 4)
    return out

t0 = time.time()
S1 = snap_addrs()
print(f"snap1: {len(S1)} addrs in [100,8000] ({time.time()-t0:.0f}s)")
time.sleep(2.0)
S2 = snap_addrs()
print(f"snap2: {len(S2)}")
time.sleep(2.0)
S3 = snap_addrs()
print(f"snap3: {len(S3)}")

# combat-hp pattern: address in all 3 snapshots, values VARY (sawtooth: up and down)
cand = []
for a in (S1 & S2 & S3):
    pass
# need values: re-read quickly for the intersection
inter = S1 & S2 & S3
print(f"intersection: {len(inter)}")
# read values at intersection, classify sawtooth
vals = {}
for a in inter:
    d = rd(a, 4)
    if len(d) == 4:
        vals[a] = struct.unpack("<I", d)[0]
print(f"re-read ok: {len(vals)}")

# sawtooth: current value differs from both extremes; we don't have v1/v2 stored (only membership).
# Instead: take addresses whose value is in [100,8000] now and which changed membership between snaps:
joined_late = (S2 & S3) - S1   # entered range later (hp dropped into range or rose)
left_early = S1 - (S2 | S3)    # left range (healed out or died)
print(f"entered-late: {len(joined_late)}, left-early: {len(left_early)}")
print(f"entered-late sample: {[hex(x) for x in list(joined_late)[:15]]}")
print(f"left-early sample: {[hex(x) for x in list(left_early)[:15]]}")

json.dump({"entered_late": [hex(x) for x in list(joined_late)[:500]],
           "left_early": [hex(x) for x in list(left_early)[:500]]},
          open(r"D:\tdsh\wow\tools\hp_tri.json", "w"), indent=1)
print("saved hp_tri.json")
