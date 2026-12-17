# -*- coding: utf-8 -*-
# _check588.py — 一次性全堆快照，查 spellId in {588, 1006} 的活体 aura 记录。
# 判形逻辑照抄 aura_reader_v11.py scan_regions（只读，不改源码）。
# 用法: python _check588.py <pid>
import ctypes, ctypes.wintypes as wt, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import numpy as np

PID = int(sys.argv[1])
IDS = np.array([588, 1006], dtype='<u4')
SERIAL_MIN, SERIAL_MAX = 1000, 2**31 - 1
DUR_MAX = 7200000
END_SLACK = 60000

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess fail'

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def regions_all():
    regions = []
    addr = 0; mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            regions.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return regions

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value] if got.value else b''

now = k32.GetTickCount()
hits = []
for base, size in regions_all():
    off = 0
    while off < size:
        n = min(16 * 1024 * 1024, size - off)
        data = rd(base + off, n)
        if data:
            cnt = len(data) // 32 * 32
            arr = np.frombuffer(data[:cnt], dtype='<u4').reshape(-1, 8)
            m = np.isin(arr[:, 0], IDS)
            m &= (arr[:, 5] == 1) & (arr[:, 6] >= SERIAL_MIN) & (arr[:, 6] <= SERIAL_MAX)
            m &= (arr[:, 3] <= DUR_MAX)
            m &= (arr[:, 3] == 0) | ((arr[:, 4] > now) & (arr[:, 4] <= now + arr[:, 3] + END_SLACK))
            for i in np.nonzero(m)[0]:
                u = arr[i]
                hits.append({'spellId': int(u[0]), 'addr': hex(base + off + int(i)*32),
                            'dur_ms': int(u[3]), 'end_left_ms': int(u[4]) - now,
                            'serial': int(u[6])})
        off += n
print(time.strftime('%H:%M:%S'), 'hits:', len(hits))
for r in hits:
    print(' ', r)
