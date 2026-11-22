import ctypes, ctypes.wintypes as wt, struct, time
import numpy as np

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 28220)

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
    if mbi.State == 0x1000 and mbi.Type == 0x20000 and mbi.Protect in (0x04, 0x40):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

def snapshot_candidates():
    """collect X where tt(X+8)==8 and 0<=top-base<0x10000 and X+0x38 heap ptr"""
    out = {}
    for base, size in regions:
        data = rd(base, size)
        if len(data) < 0x200:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
        u8 = np.frombuffer(data, dtype=np.uint8)
        n = len(u)
        m = n - 8
        top = u[5:m]
        bs = u[6:m+1]
        G = u[7:m+2]
        diff = top - bs
        gok = (G > 0x1000000) & (G < 0x7FFFFFFFFFFF)
        ok = (diff >= 0) & (diff < 0x10000) & (bs > 0x1000000) & (top < 0x7FFFFFFFFFFF) & gok
        ks = np.nonzero(ok)[0]
        for k in ks:
            kk = int(k) + 5
            byte_off = kk * 8 - 0x20
            if byte_off < 0 or byte_off + 8 > len(u8):
                continue
            if u8[byte_off] != 8:
                continue
            X = base + kk * 8 - 0x28
            out[X] = int(G[k])
    return out

t0 = time.time()
snap1 = snapshot_candidates()
print(f"snapshot1: {len(snap1)} candidates ({time.time()-t0:.1f}s)")
time.sleep(0.4)
t0 = time.time()
snap2 = snapshot_candidates()
print(f"snapshot2: {len(snap2)} candidates ({time.time()-t0:.1f}s)")

# stable l_G + aligned self-ref in G
final = []
for X, G in snap1.items():
    if X not in snap2 or snap2[X] != G:
        continue
    gd = rd(G, 0x2000)
    if not gd:
        continue
    pat = X.to_bytes(8, "little")
    offs = [i for i in range(0, len(gd) - 7, 8) if gd[i:i+8] == pat]
    if offs:
        final.append((X, G, offs))
        print(f"*** STABLE lua_State {X:#x} l_G={G:#x} mainthread@G+{[hex(o) for o in offs]}")

print(f"\nfinal verified: {len(final)}")
if final:
    import json
    json.dump([{"X": hex(a), "G": hex(b), "mainthread_offs": [hex(o) for o in c]} for a, b, c in final],
              open(r"D:\tdsh\wow\tools\lstate_found.json", "w"), indent=1)
    print("saved lstate_found.json")
