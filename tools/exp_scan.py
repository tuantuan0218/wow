# -*- coding: utf-8 -*-
# exp_scan.py - GetTime 锚定扫 expiration：float ∈ [G, G+7200]
import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

PID = 22312
G_ANCHOR = 18783.264     # 用户 06:30 左右跑 print(GetTime()) 的值
G_NOW_MIN = G_ANCHOR     # 扫描时实际 G 更大（时间过去了），区间放宽
LO_V, HI_V = 18780.0, 26200.0   # [锚, +2小时]

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b''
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
print(f'regions: {len(regions)}', flush=True)

CH = 16 * 1024 * 1024
# float 位形换算 u32 区间
lo_u = struct.unpack('<I', struct.pack('<f', LO_V))[0]
hi_u = struct.unpack('<I', struct.pack('<f', HI_V))[0]
LO, HI = np.uint64(lo_u), np.uint64(hi_u)
print(f'u32 range: {lo_u}..{hi_u} (float {LO_V}..{HI_V})', flush=True)

addrs, vals = [], []
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CH, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 4) * 4
        arr = np.frombuffer(data[:cnt], dtype='<u4').astype(np.uint64)
        m = (arr >= LO) & (arr <= HI)
        idx = np.nonzero(m)[0]
        if len(idx):
            addrs.append(base + off + idx * 4)
            vals.append(arr[idx])
        off += n
addrs = np.concatenate(addrs) if addrs else np.array([], dtype=np.uint64)
vals = np.concatenate(vals) if vals else np.array([], dtype=np.uint64)
print(f'float hits in range: {len(addrs)} ({time.time()-t0:.0f}s)', flush=True)

# 分桶：GetTime 当前值带（18780..18900） vs 未来到期（18900..26200）
f = np.frombuffer(vals.astype(np.uint32).tobytes(), dtype='<f4').astype(np.float64)
gt_mask = (f >= 18780) & (f <= 18960)
fut_mask = (f > 18960)
gt = addrs[gt_mask]
fut = addrs[fut_mask]
print(f'GetTime-like (now band): {len(gt)}')
print(f'future-expiration-like: {len(fut)}')

# GetTime 候选：附近 ±0x40 内还有同值兄弟（每帧更新区）
gt_list = sorted(int(x) for x in gt)
# 未来到期聚类（0x400 内合并）
fut_list = sorted(int(x) for x in fut)
clusters = []
if fut_list:
    start = prev = fut_list[0]; cnt = 1
    for x in fut_list[1:]:
        if x - prev < 0x400:
            prev = x; cnt += 1
        else:
            clusters.append((start, prev, cnt)); start = prev = x; cnt = 1
    clusters.append((start, prev, cnt))
clusters.sort(key=lambda c: -c[2])
print('future clusters:')
for s, e, c in clusters[:12]:
    print(f'  {s:#x} .. {e:#x} ({c})')
json.dump({'gt_candidates': [hex(x) for x in gt_list[:50]],
           'future_clusters': [[hex(s), hex(e), c] for s, e, c in clusters[:30]],
           'total_fut': len(fut_list)},
          open(r'D:\tdsh\wow\tools\exp_scan.json', 'w'), indent=1)
print('saved exp_scan.json')
