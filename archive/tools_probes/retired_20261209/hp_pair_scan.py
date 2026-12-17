# -*- coding: utf-8 -*-
# hp_pair_scan.py <pid> <value> [near_value] - 扫 u32 值，按邻近密度聚类
# 用法: python hp_pair_scan.py 22312 1557 [1557]
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

PID = int(sys.argv[1]); VAL = int(sys.argv[2])
NEAR = int(sys.argv[3]) if len(sys.argv) > 3 else VAL
OUT = sys.argv[4] if len(sys.argv) > 4 else r"D:\tdsh\wow\tools\hp_candidates.json"

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    size = mbi.RegionSize
    if mbi.State == 0x1000 and not (mbi.Protect & 0x100) and not (mbi.Protect & 0x01) \
       and (mbi.Type == 0x20000):   # MEM_PRIVATE only (heap/stack)
        regions.append((int(base), size))
    addr = int(base) + max(size, 0x1000)

total = sum(s for _, s in regions)
print(f"private regions={len(regions)} total={total/1e9:.2f}GB  searching {VAL} (0x{VAL:x})", flush=True)

CH = 32 * 1024 * 1024
hits = []          # (va)
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CH, size - off)
        data = rd(base + off, n)
        if data:
            m = len(data) // 4
            arr = np.frombuffer(data[:m*4], dtype='<u4')
            idx = np.nonzero(arr == VAL)[0]
            for i in idx:
                hits.append(base + off + int(i) * 4)
        off += n
    if time.time() - t0 > 240:
        print("...time cap"); break
print(f"hits={len(hits)} in {time.time()-t0:.0f}s", flush=True)

# 密度聚类：以每个命中为锚，窗口 ±0x200 内的命中数
hs = np.array(sorted(hits), dtype=np.int64)
if len(hs) == 0:
    print("no hits"); sys.exit(0)
dens = []
for i, a in enumerate(hs):
    lo = np.searchsorted(hs, a - 0x200)
    hi = np.searchsorted(hs, a + 0x200)
    dens.append((hi - lo, int(a)))
dens.sort(reverse=True)
print("--- top clusters (count within ±0x200) ---")
seen = set()
top = []
for cnt, a in dens:
    if cnt < 3: break
    if any(abs(a - x) < 0x200 for x in seen): continue
    seen.add(a); top.append((cnt, a))
    lo = np.searchsorted(hs, a - 0x200); hi = np.searchsorted(hs, a + 0x200)
    win = hs[lo:hi]
    rels = [hex(int(x) - a) for x in win[:20]]
    vals = [hex(int(np.frombuffer(rd(a, 4), dtype='<u4')[0]))] if rd(a, 4) else None
    print(f"  @{a:#x} count={cnt} window={rels}")
    if len(top) >= 25: break
json.dump({"value": VAL, "hits": [hex(int(x)) for x in hits],
           "clusters": [(int(c), hex(int(a))) for c, a in top]},
          open(OUT, "w"))
print(f"saved {OUT} ({len(hits)} hits)")