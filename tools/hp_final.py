import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
CUR = 1545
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

SPECIAL = {0x29229834cd4, 0x29229834cec}
print(f"baseline scan: all u32 == {CUR} ...")
base_addrs = []
for base, size in regions:
    data = rd(base, size)
    if len(data) < 4:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 4)], dtype=np.uint32)
    for k in np.nonzero(u == CUR)[0]:
        base_addrs.append(base + int(k) * 4)
print(f"baseline: {len(base_addrs)} addresses == {CUR}")
json.dump([hex(a) for a in base_addrs], open(r"D:\tdsh\wow\tools\hp_baseline2.json", "w"))

print("\n>>> NOW: MAKE YOUR HP DROP (enter water / take hits) <<<")
print(">>> monitoring for 120 seconds <<<")

t0 = time.time()
deviated = {}
checked = 0
while time.time() - t0 < 120:
    for a in base_addrs:
        d = rd(a, 4)
        if len(d) == 4:
            v = struct.unpack("<I", d)[0]
            if v != CUR:
                deviated[a] = v
    checked += 1
    if deviated and checked % 4 == 0:
        by_val = {}
        for a, v in deviated.items():
            by_val.setdefault(v, []).append(a)
        top = sorted(by_val.items(), key=lambda x: -len(x[1]))[:6]
        print(f"  t={time.time()-t0:5.1f}s deviated={len(deviated)}: " +
              " | ".join(f"v={v}x{len(l)}" for v, l in top), flush=True)
        # check if special addresses deviated
        for s in SPECIAL:
            if s in deviated:
                print(f"  *** SPECIAL {s:#x} deviated to {deviated[s]} ***")
    if len(deviated) <= 8 and len(deviated) > 0 and checked > 8:
        print(f"\nCONVERGED at t={time.time()-t0:.1f}s:")
        for a, v in sorted(deviated.items()):
            mark = " ***SPECIAL" if a in SPECIAL else ""
            print(f"  {a:#x} = {v}{mark}")
        break
    time.sleep(0.6)

json.dump({hex(a): v for a, v in deviated.items()},
          open(r"D:\tdsh\wow\tools\hp_final.json", "w"), indent=1)
print("saved hp_final.json")
