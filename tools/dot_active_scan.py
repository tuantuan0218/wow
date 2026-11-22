# -*- coding: utf-8 -*-
# dot_active_scan.py - 用玩家池同构特征过滤 589 命中：addr-4=slot(<64) 且 addr+8..+0x30 有 300 网格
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

CH = 16 * 1024 * 1024
t0 = time.time()
cands = []
for base, size in regions:
    off = 0
    while off < size:
        n = min(CH, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 4) * 4
        arr = np.frombuffer(data[:cnt], dtype='<u4')
        for sid in (589, 2944, 15286):
            idx = np.nonzero(arr == sid)[0]
            for k in idx:
                ki = int(k)
                if ki < 1 or ki + 12 > len(arr): continue
                slot = int(arr[ki - 1])
                # 玩家池模式：slot < 64，且 ID 后方 4~10 个 u32 内有 >=2 个 300
                after = arr[ki+2:ki+12]
                n300 = int((after == 300).sum())
                if slot < 64 and n300 >= 2:
                    cands.append((base + off + ki*4, sid, slot, n300))
        off += n
print(f'active-pool candidates: {len(cands)} ({time.time()-t0:.0f}s)')
for a, s, slot, n300 in cands[:30]:
    print(f'  {hex(a)} id={s} slot={slot} n300={n300}')
