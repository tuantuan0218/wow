# -*- coding: utf-8 -*-
# aura_id_scan.py - 全堆扫 7 个已确认 spell ID，找聚集簇（aura 池）
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

PID = 22312
IDS = [1006, 2791, 14818, 15473, 20762, 429959, 1248406]
NAME = {1006: '心灵之火', 2791: '韧', 14818: '神圣之灵', 15473: '暗影形态',
        20762: '灵魂石', 429959: '精神饱满', 1248406: '进食充分'}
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

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f"regions: {len(regions)}, {sum(s for _,s in regions)/2**20:.0f} MB")

CH = 16 * 1024 * 1024
hits = []  # (addr, id)
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CH, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 4) * 4
        arr = np.frombuffer(data[:cnt], dtype='<u4')
        for sid in IDS:
            idx = np.nonzero(arr == sid)[0]
            for k in idx:
                hits.append((base + off + int(k)*4, sid))
        off += n
print(f"total ID hits: {len(hits)} ({time.time()-t0:.0f}s)")

# 按值分布
from collections import Counter
c = Counter(sid for _, sid in hits)
for sid, n in c.most_common():
    print(f"  {NAME[sid]}({sid}): {n} hits")

# 聚类：不同 ID 在 0x400 内聚组
hits.sort()
groups = []
cur = [hits[0]] if hits else []
for a, sid in hits[1:]:
    if a - cur[-1][0] <= 0x400:
        cur.append((a, sid))
    else:
        if len({s for _, s in cur}) >= 2:
            groups.append(cur)
        cur = [(a, sid)]
if len({s for _, s in cur}) >= 2:
    groups.append(cur)
groups.sort(key=lambda g: -len({s for _, s in g}))
print(f"--- multi-ID clusters: {len(groups)} ---")
for g in groups[:12]:
    ids_in = sorted({s for _, s in g})
    print(f"cluster {hex(g[0][0])}..{hex(g[-1][0])} ({len(g)} hits, {len(ids_in)} IDs): {[NAME[s] for s in ids_in]}")
json.dump([[hex(a), sid] for a, sid in hits], open(r"D:\tdsh\wow\tools\aura_id_hits.json", "w"), indent=0)
json.dump([[hex(g[0][0]), hex(g[-1][0]), len(g), sorted({s for _, s in g})] for g in groups],
          open(r"D:\tdsh\wow\tools\aura_id_clusters.json", "w"), indent=1)
print("saved aura_id_clusters.json")
