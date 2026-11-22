import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
HP = 1523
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

def scan_hp():
    out = []
    for base, size in regions:
        data = rd(base, size)
        if len(data) < 4:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 4)], dtype=np.uint32)
        ks = np.nonzero(u == HP)[0]
        for k in ks:
            out.append(base + int(k) * 4)
    return out

t0 = time.time()
s1 = scan_hp()
print(f"pass1: {len(s1)} addresses == {HP} ({time.time()-t0:.1f}s)")
time.sleep(2.0)
s2 = scan_hp()
print(f"pass2: {len(s2)} (stable check)")
stable = sorted(set(s1) & set(s2))
print(f"stable: {len(stable)}")

# enrich: check neighbors for maxHealth-like bigger value within +/-0x20
enriched = []
for a in stable:
    d = rd(a - 0x20, 0x60)
    if len(d) < 0x60:
        continue
    u = struct.unpack_from("<24I", d, 0)
    bigger = [v for v in u if HP < v <= 200000]
    enriched.append((a, bigger[:3]))

json.dump({"hp": HP, "addrs": [hex(a) for a in stable],
           "enriched": [[hex(a), [hex(x) for x in b]] for a, b in enriched[:80]]},
          open(r"D:\tdsh\wow\tools\hp_scan1.json", "w"), indent=1)
print(f"saved hp_scan1.json; sample enriched:")
for a, b in enriched[:10]:
    print(f"  {a:#x} bigger-neighbors={b}")
