# -*- coding: utf-8 -*-
# _diagnose_reader.py — 一次性诊断：活体全堆扫 + 各过滤阶段计数
# 目的：搞清楚为什么用户身上真实存在的 心火(8914)/神圣之灵(2791) 全堆扫认不出来。
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 40700

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess fail'


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('PartitionId', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]


def regions_all():
    regions = []
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            regions.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return regions


def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


KNOWN_IDS = np.array(sorted([8914, 10952, 2791, 19852, 15473, 20762, 429959, 1248406,
                             589, 2944, 15286]), dtype='<u4')
now = k32.GetTickCount()

stats = {'sid_hit': 0, 'u5u6': 0, 'dur': 0, 'endwin': 0, 'fire_infer': 0}
samples = []
t0 = time.time()
for base, size in regions_all():
    off = 0
    while off < size:
        n = min(16 * 1024 * 1024, size - off)
        data = rd(base + off, n)
        if not data:
            off += n
            continue
        cnt = len(data) // 32 * 32
        arr = np.frombuffer(data[:cnt], dtype='<u4').reshape(-1, 8)
        m0 = np.isin(arr[:, 0], KNOWN_IDS)
        if m0.any():
            stats['sid_hit'] += int(m0.sum())
            m1 = m0 & (arr[:, 5] == 1)
            m2 = m1 & (arr[:, 6] >= 1000)
            m3 = m2 & (arr[:, 3] <= 7200000)
            m4 = m3 & ((arr[:, 3] == 0) | ((arr[:, 4] > now)
                       & (arr[:, 4] <= now + arr[:, 3] + 60000)))
            stats['u5u6'] += int(m1.sum())
            stats['dur'] += int(m3.sum())
            stats['endwin'] += int(m4.sum())
            for i in np.nonzero(m0)[0][:6]:
                u = arr[i]
                samples.append((int(u[0]), int(u[3]), int(u[4]), int(u[5]), int(u[6]),
                                hex(base + off + int(i) * 32)))
        # 心火家族形状
        mf = (~m0) & (arr[:, 5] == 1) & (arr[:, 6] >= 2_500_000) & (arr[:, 6] <= 4_500_000) \
            & (np.abs(arr[:, 3].astype(np.int64) - 600000) <= 5000) \
            & (arr[:, 4] > now) & (arr[:, 4] <= now + arr[:, 3] + 60000)
        if mf.any():
            stats['fire_infer'] += int(mf.sum())
        off += n

print(f'全堆扫用时 {time.time()-t0:.1f}s')
print('过滤漏斗:', stats)
print('sid 命中样本（前 12 条）:')
for s in samples[:12]:
    sid, dur, end, u5, ser, addr = s
    left = end - now
    print(f'  sid={sid} dur={dur/1000:.0f}s left={left/1000:.1f}s u5={u5} serial={ser} @{addr}')
