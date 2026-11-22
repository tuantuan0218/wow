# -*- coding: utf-8 -*-
# delta_scan.py - 10秒双快照差分：抓 Δ==10.0(f32)/10/10000(u32) 的计时字段 -> aura 条目区
import ctypes, ctypes.wintypes as wt, struct, sys, time
import numpy as np

PID = 22312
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
        if 0x26f00000000 <= base < 0x27200000000:
            regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f"regions: {len(regions)}, {sum(s for _,s in regions)/2**20:.0f} MB")

CH = 16 * 1024 * 1024
# 值域：秒/ms 计时 [100,1e8] + float32 计时位形 [0x42C80000, 0x4AA00000]
def pass_scan():
    addrs, vals = [], []
    for base, size in regions:
        off = 0
        while off < size:
            n = min(CH, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            cnt = (len(data) // 4) * 4
            arr = np.frombuffer(data[:cnt], dtype='<u4').astype(np.uint64)
            m = ((arr >= 100) & (arr <= 100000000)) | ((arr >= 1120403456) & (arr <= 1252510720))
            idx = np.nonzero(m)[0]
            if len(idx):
                addrs.append(base + off + idx * 4)
                vals.append(arr[idx])
            off += n
    if not addrs:
        return np.array([], dtype=np.uint64), np.array([], dtype=np.uint64)
    return np.concatenate(addrs), np.concatenate(vals)

t0 = time.time()
a1, v1 = pass_scan()
print(f"pass1: {len(a1)} candidates ({time.time()-t0:.0f}s)")
time.sleep(10)
t0 = time.time()
a2, v2 = pass_scan()
print(f"pass2: {len(a2)} candidates ({time.time()-t0:.0f}s)")

# 配对：分块流式，避免峰值内存
order = np.argsort(a1)
a1s, v1s = a1[order], v1[order]
hits = []
BLK = 4000000
for i in range(0, len(a2), BLK):
    a2b, v2b = a2[i:i+BLK], v2[i:i+BLK]
    pos = np.searchsorted(a1s, a2b)
    okb = pos < len(a1s)
    posc = np.clip(pos, 0, max(len(a1s)-1, 0))
    same = okb & (a1s[posc] == a2b)
    if not same.any(): continue
    va = a2b[same]; old = v1s[posc[same]].astype(np.uint32); new = v2b[same].astype(np.uint32)
    d32 = new.astype(np.int64) - old.astype(np.int64)
    of = np.frombuffer(old.tobytes(), dtype='<f4').astype(np.float64)
    nf = np.frombuffer(new.tobytes(), dtype='<f4').astype(np.float64)
    df = nf - of
    m_hit = ((df > 9.4) & (df < 10.6)) | (d32 == 10) | (d32 == 10000)
    if m_hit.any():
        hits.append(va[m_hit])
hits = np.concatenate(hits) if hits else np.array([], dtype=np.uint64)
print(f"Δ10 hits: {len(hits)}")
hs = np.sort(hits)
# 聚类（相邻 <0x1000 合并成簇）
clusters = []
if len(hs):
    start = prev = int(hs[0]); cnt = 1
    for x in hs[1:]:
        x = int(x)
        if x - prev < 0x1000:
            prev = x; cnt += 1
        else:
            clusters.append((start, prev, cnt)); start = prev = x; cnt = 1
    clusters.append((start, prev, cnt))
clusters.sort(key=lambda c: -c[2])
print("top clusters (start, end, count):")
for s, e, c in clusters[:15]:
    print(f"  {s:#x} .. {e:#x}  ({c})")
np.save(r"D:\tdsh\wow\tools\delta_hits.npy", hs)
import json
json.dump([[hex(s), hex(e), c] for s, e, c in clusters[:40]],
          open(r"D:\tdsh\wow\tools\delta_clusters.json", "w"), indent=1)
print("saved delta_clusters.json")
