import ctypes, ctypes.wintypes as wt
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
print(f"{len(regions)} regions {sum(s for _, s in regions)//1048576}MB")

cand = []
for base, size in regions:
    data = rd(base, size)
    if len(data) < 0x100:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    n = len(u)
    m = n - 8
    top = u[5:m]
    bs = u[6:m+1]
    G = u[7:m+2]
    gok = (G > 0x1000000) & (G < 0x7FFFFFFFFFFF)
    ok = (bs <= top) & (top - bs < 0x800) & (bs > 0x1000000) & (top < 0x7FFFFFFFFFFF) & gok
    ks = np.nonzero(ok)[0]
    for k in ks[:60]:
        kk = int(k) + 5
        X = base + kk * 8 - 0x28
        cand.append((X, int(u[kk]), int(u[kk+1]), int(u[kk+2])))
print(f"tight candidates: {len(cand)}")

verified = []
for X, top, bs, G in cand[:800]:
    gd = rd(G, 0x800)
    if not gd:
        continue
    if X.to_bytes(8, "little") in gd:
        st = rd(X, 0x90)
        if len(st) < 0x90:
            continue
        if st[0x7F] == 0 and st[0x7E] in (0, 1):
            verified.append((X, G, top, bs))
            print(f"*** lua_State {X:#x} l_G={G:#x} top={top:#x} base={bs:#x} used={top-bs:#x} hookmask={st[0x7D]:#x} allowhook={st[0x7E]}")
            print(f"    dump: {st[:72].hex()}")
print(f"verified: {len(verified)}")

if verified:
    import json
    json.dump([{"X": hex(a), "G": hex(b), "top": hex(c), "base": hex(d)} for a, b, c, d in verified],
              open(r"D:\tdsh\wow\tools\lstate_found.json", "w"), indent=1)
    print("saved lstate_found.json")
