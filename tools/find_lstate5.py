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
    if mbi.State == 0x1000 and mbi.Type in (0x20000, 0x40000) and mbi.Protect in (0x04, 0x40, 0x404, 0x104):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f"{len(regions)} regions {sum(s for _, s in regions)//1048576}MB (private+mapped)")

def snap():
    out = {}
    for base, size in regions:
        data = rd(base, size)
        if len(data) < 0x200:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
        u8 = np.frombuffer(data, dtype=np.uint8)
        n = len(u)
        m = n - 8
        top = u[5:m]; bs = u[6:m+1]; G = u[7:m+2]
        diff = top - bs
        gok = (G > 0x1000000) & (G < 0x7FFFFFFFFFFF)
        ok = (diff >= 0) & (diff < 0x2000) & (bs > 0x1000000) & (top < 0x7FFFFFFFFFFF) & gok
        ks = np.nonzero(ok)[0]
        for k in ks:
            kk = int(k) + 5
            bo = kk * 8 - 0x20
            if bo < 0 or bo >= len(u8) or u8[bo] != 8:
                continue
            X = base + kk * 8 - 0x28
            out[X] = int(G[k])
    return out

s1 = snap()
print(f"snap1: {len(s1)}")
time.sleep(0.5)
s2 = snap()
print(f"snap2: {len(s2)}")

stable = [(X, G) for X, G in s1.items() if s2.get(X) == G]
print(f"l_G stable: {len(stable)}")

final = []
for X, G in stable:
    gd = rd(G, 0x2000)
    if not gd:
        continue
    offs = [i for i in range(0, len(gd) - 7, 8) if gd[i:i+8] == X.to_bytes(8, "little")]
    if offs:
        final.append((X, G, offs[0]))
        print(f"*** L={X:#x} G={G:#x} mainthread@G+{offs[0]:#x}")
print(f"final: {len(final)}")

if final:
    json_out = [{"X": hex(a), "G": hex(b), "main_off": hex(c)} for a, b, c in final]
    import json
    json.dump(json_out, open(r"D:\tdsh\wow\tools\lstate_final.json", "w"), indent=1)
    print("saved")
