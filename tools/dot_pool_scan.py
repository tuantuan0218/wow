# -*- coding: utf-8 -*-
# dot_pool_scan.py - 全堆扫 DoT spell ID（589/2944/15286）找目标 aura 池
import ctypes, ctypes.wintypes as wt, struct, time
import numpy as np

PID = 22312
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
    if not k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b''
    return buf.raw[:got.value]

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(ctypes.c_void_p(h), ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

DOTS = [589, 2944, 15286]
hits = []
CH = 16 * 1024 * 1024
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
        for sid in DOTS:
            idx = np.nonzero(arr == sid)[0]
            for k in idx:
                hits.append((base + off + int(k) * 4, sid))
        off += n
print(f'DoT hits: {len(hits)} ({time.time()-t0:.0f}s)')
from collections import Counter
print(Counter(s for _, s in hits))
hits.sort()
groups = []
cur = [hits[0]] if hits else []
for a, s in hits[1:]:
    if a - cur[-1][0] <= 0x400:
        cur.append((a, s))
    else:
        groups.append(cur); cur = [(a, s)]
if cur: groups.append(cur)
groups.sort(key=lambda g: -len({s for _, s in g}))
for g in groups[:8]:
    ids = sorted({s for _, s in g})
    print(f'{hex(g[0][0])}..{hex(g[-1][0])} ({len(g)}h {len(ids)}IDs) ids={ids}')
