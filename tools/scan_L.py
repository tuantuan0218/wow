# -*- coding: utf-8 -*-
# scan_L.py - 全堆扫 lua_State：numpy 预筛 quad-pointer+top>=base 模式，逐一验证 g->registry(tt=5)
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

def ishp(v):
    return 0x100000000 < v < 0x800000000000

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        # 限定本轮堆段（0x26f-0x272），L 与 API 表同段
        if 0x26f00000000 <= base < 0x27200000000:
            regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f"heap regions: {len(regions)}, total {sum(s for _, s in regions)/2**20:.0f} MB")

CHUNK = 16 * 1024 * 1024
LO, HI = np.uint64(0x100000000), np.uint64(0x800000000000)
cands = []
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        if len(arr) < 5: off += n; continue
        p1, p2, p3, p4 = arr[:-3], arr[1:-2], arr[2:-1], arr[3:]
        m = ((p1 >= LO) & (p1 < HI) & (p2 >= LO) & (p2 < HI) &
             (p3 >= LO) & (p3 < HI) & (p4 >= LO) & (p4 < HI) &
             (p1 >= p2) & ((p1 - p2) < np.uint64(0x40000)) &
             (p3 >= p2 - np.uint64(0x3000)) & (p3 <= p1 + np.uint64(0x3000)))
        idx = np.nonzero(m)[0]
        for k in idx:
            L = base + off + int(k) * 8 - 0x28  # top 在 L+0x28
            if L > 0:
                cands.append((L, int(p1[k]), int(p2[k]), int(p3[k])))
        off += n
print(f"quad-pointer candidates: {len(cands)} ({time.time()-t0:.0f}s)")

# 二阶段验证：单次读 L 结构（避免跨读竞态），g->registry TValue tt==5
found = []
for L, top, base_, g in cands[:60000]:
    if not (ishp(g) and ishp(top) and ishp(base_)): continue
    Lb = rd(L, 0x48)
    if len(Lb) < 0x48: continue
    t2, b2, g2, ci = struct.unpack_from('<QQQQ', Lb, 0x28)
    if not (ishp(g2) and ishp(t2) and ishp(b2) and ishp(ci)): continue
    if not (b2 <= t2 and t2 - b2 < 0x40000): continue
    if not (b2 - 0x3000 <= ci <= t2 + 0x3000): continue
    regb = rd(g2 + 0xb8, 16)
    if len(regb) < 16: continue
    rv = struct.unpack_from('<Q', regb, 0)[0]
    rtt = regb[8]
    if rtt != 5 or not ishp(rv): continue
    rtt2 = rd(rv + 0x10, 1)
    if not rtt2 or rtt2[0] != 5: continue
    found.append({'L': hex(L), 'top': hex(t2), 'base': hex(b2), 'G': hex(g2), 'registry': hex(rv)})
    print(f"L={L:#x} G={g2:#x} registry={rv:#x} top-base={t2-b2:#x}")
    if len(found) >= 5:
        break

json.dump(found, open(r"D:\tdsh\wow\tools\l_scan.json", "w"), indent=1)
print(f"verified L: {len(found)}; saved l_scan.json")
