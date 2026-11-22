import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
GAME_PID = 20812
HEAP_LO, HEAP_HI = 0x1000000, 0x7FFFFFFFFFFF
RD_LO, RD_HI = BASE + 0x42be000, BASE + 0x42be000 + 0x19f8c9e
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

# ---- pass 1: tt==8 + layout candidates ----
t0 = time.time()
cands = {}
for base, size in regions:
    data = rd(base, size)
    if len(data) < 0x100:
        continue
    u8 = np.frombuffer(data, dtype=np.uint8)
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    # tt byte == 8 at offsets where (offset - 8) % 8 == 0 (8-aligned L base)
    tt_pos = np.nonzero(u8 == 8)[0]
    for tp in tt_pos:
        X = base + tp - 8
        if X < HEAP_LO or X % 8 != 0 or X > HEAP_HI:
            continue
        d = data[tp - 8:tp - 8 + 0x48]
        if len(d) < 0x48:
            continue
        top, base_, lG, ci = struct.unpack_from("<QQQQ", d, 0x28)
        if (HEAP_LO <= base_ <= top <= HEAP_HI and 0 <= top - base_ <= 0x20000
                and HEAP_LO <= lG <= HEAP_HI and HEAP_LO <= ci <= HEAP_HI and lG != X):
            cands[X] = lG
print(f"pass1 candidates: {len(cands)} ({time.time()-t0:.0f}s)")

# ---- pass 2: reference count across whole memory ----
t0 = time.time()
cand_arr = np.array(sorted(cands.keys()), dtype=np.uint64)
refcount = {int(c): 0 for c in cand_arr}
reflocs = {int(c): [] for c in cand_arr}
for base, size in regions:
    data = rd(base, size)
    if len(data) < 8:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    us = np.sort(u)
    for c in cand_arr:
        idx = np.searchsorted(us, c)
        if idx < len(us) and us[idx] == c:
            refcount[int(c)] += 1
            if len(reflocs[int(c)]) < 3:
                # find one location
                j = np.nonzero(u == c)[0][:1]
                reflocs[int(c)].append(base + int(j[0]) * 8)
print(f"pass2 refcount done ({time.time()-t0:.0f}s)")

ranked = sorted(refcount.items(), key=lambda x: -x[1])
print("\nL candidates by reference count:")
for v, c in ranked[:12]:
    G = cands.get(v, 0)
    print(f"  L={v:#x} refs={c} G={G:#x} refsites={[hex(x) for x in reflocs[v]]}")

json.dump([{"L": hex(v), "refs": c, "G": hex(cands.get(v, 0)),
            "refsites": [hex(x) for x in reflocs[v]]} for v, c in ranked[:20]],
          open(r"D:\tdsh\wow\tools\l_refcount.json", "w"), indent=1)
print("saved l_refcount.json")
