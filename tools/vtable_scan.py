import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
# .rdata range (vtables live here) and .text range (function ptrs)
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
print(f"{len(regions)} RW regions, {sum(s for _, s in regions)//1048576}MB")

# pass 1: collect vtable candidates and object refs
vt_refcount = {}      # vtable VA -> refcount
obj_samples = {}      # vtable VA -> list of (obj_addr, region)
rdata_lookup = np.arange(RD_LO, RD_HI, 8, dtype=np.uint64)  # not needed; direct check

for base, size in regions:
    data = rd(base, size)
    if len(data) < 0x100:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    # candidates: u in .rdata range
    mask = (u >= RD_LO) & (u < RD_HI)
    idxs = np.nonzero(mask)[0]
    for k in idxs:
        vt = int(u[k])
        c = vt_refcount.get(vt, 0) + 1
        vt_refcount[vt] = c
        if c <= 3:
            obj_samples.setdefault(vt, []).append(base + int(k) * 8)

print(f"raw .rdata-ptr values: {len(vt_refcount)}")

# pass 2: validate vtable = array of >=6 .text pointers
valid_vt = {}
for vt, cnt in vt_refcount.items():
    t = rd(vt, 0x40)
    if len(t) < 0x40:
        continue
    ptrs = struct.unpack_from("<8Q", t, 0)
    if all(TX_LO <= p < TX_HI for p in ptrs[:6]):
        valid_vt[vt] = cnt
print(f"valid vtables (6+ .text fn ptrs): {len(valid_vt)}")

# pass 3: object counts per valid vtable
top = sorted(valid_vt.items(), key=lambda x: -x[1])[:25]
print("\ntop vtables by object count:")
for vt, cnt in top:
    print(f"  vt {vt:#x} objects={cnt}")

# pass 4: for interesting vtables (cnt in 1..3 = player-like, 10..200 = units), verify objects
def inspect_obj(obj_addr, vt):
    d = rd(obj_addr, 0x60)
    if len(d) < 0x60:
        return None
    vals = struct.unpack_from("<12Q", d, 0)
    guid_like = [v for v in vals if 0x0100000000000000 <= v < 0x0300000000000000]
    return vals, guid_like

print("\nplayer-like objects (vtable refcount 1..3):")
for vt, cnt in top:
    if 1 <= cnt <= 3:
        for oa in obj_samples.get(vt, [])[:2]:
            r = inspect_obj(oa, vt)
            if r:
                vals, gl = r
                print(f"  vt {vt:#x} obj {oa:#x} guid-like={[hex(x) for x in gl]}")
                print(f"    fields: {[hex(v) for v in vals[:8]]}")

print("\nunit-like objects (vtable refcount 10..300): sample guid fields")
for vt, cnt in top:
    if 10 <= cnt <= 300:
        found_guids = []
        for oa in obj_samples.get(vt, [])[:4]:
            r = inspect_obj(oa, vt)
            if r:
                vals, gl = r
                if gl:
                    found_guids.append((oa, [hex(x) for x in gl]))
        if found_guids:
            print(f"  vt {vt:#x} objects={cnt}:")
            for oa, gl in found_guids:
                print(f"    obj {oa:#x} guid={gl}")
            break
