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

TRACK = [0x29229834cd4, 0x29229834cec]
print("tracking hp candidates (30s series):")
series = {a: [] for a in TRACK}
t0 = time.time()
while time.time() - t0 < 30:
    row = []
    for a in TRACK:
        d = rd(a, 4)
        v = struct.unpack("<I", d)[0] if len(d) == 4 else None
        series[a].append(v)
        row.append(str(v))
    print(f"  t={time.time()-t0:5.1f}s  " + "  ".join(row), flush=True)
    time.sleep(1.0)

# backtrace object heads for both addresses
for a in TRACK:
    back = rd(a - 0x4000, 0x4000)
    if len(back) < 8:
        print(f"\n{a:#x}: backtrace read failed")
        continue
    u = np.frombuffer(back, dtype=np.uint64)
    heads = []
    for j in range(len(u) - 1, -1, -1):
        v = int(u[j])
        if RD_LO <= v < RD_HI:
            t = rd(v, 0x40)
            if len(t) >= 0x30:
                ptrs = struct.unpack_from("<6Q", t, 0)
                if all(TX_LO <= p < TX_HI for p in ptrs):
                    heads.append((a - 0x4000 + j * 8, v, a - (a - 0x4000 + j * 8)))
    print(f"\n{a:#x}: candidate object heads (within 16KB back):")
    for oa, vt, dist in heads[:6]:
        print(f"  obj {oa:#x} vt={vt:#x} dist={dist:#x}")
        d = rd(oa, 0x40)
        print(f"    fields: {d[:32].hex()}")
