# -*- coding: utf-8 -*-
# exp_scan2.py - expiration + 邻域 spellId 组合判据：float ∈ 值域 且 ±0x100 内有 KNOWN ID
import ctypes, ctypes.wintypes as wt, struct, time, json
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

KNOWN = [1006, 2791, 14818, 15473, 429959, 1248406, 20762, 589, 2944, 15286]
lo_u = struct.unpack('<I', struct.pack('<f', 18780.0))[0]
hi_u = struct.unpack('<I', struct.pack('<f', 26200.0))[0]
LO, HI = np.uint64(lo_u), np.uint64(hi_u)
CH = 16 * 1024 * 1024

results = []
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
        if not m.any():
            off += n; continue
        # 邻域 spellId mask（±25 u32 = ±0x100）
        kin = np.isin(arr, KNOWN)
        # 滑窗：cumsum 技巧
        cs = np.concatenate([[0], np.cumsum(kin.astype(np.int32))])
        w = 26
        near = (cs[np.minimum(np.arange(len(arr)) + w, len(arr))] -
                cs[np.maximum(np.arange(len(arr)) - w, 0)]) > 0
        both = m & near
        idx = np.nonzero(both)[0]
        for k in idx:
            ki = int(k)
            # 找邻近的 KNOWN ID
            lo_i, hi_i = max(0, ki-26), min(len(arr), ki+26)
            for j in range(lo_i, hi_i):
                if int(arr[j]) in KNOWN:
                    results.append((base + off + ki*4, float(struct.unpack('<f', struct.pack('<I', int(arr[ki])))[0]),
                                    int(arr[j]), base + off + j*4))
                    break
        off += n
print(f'expiration+spellId pairs: {len(results)} ({time.time()-t0:.0f}s)')
NAME = {1006:'心灵之火', 2791:'韧', 14818:'圣灵', 15473:'暗影', 429959:'精神', 1248406:'进食', 20762:'灵魂石', 589:'痛', 2944:'瘟疫', 15286:'拥抱'}
for va, fv, sid, idva in results[:40]:
    print(f'  exp@{va:#x} = {fv:.1f}  <->  {NAME.get(sid, sid)}({sid})@{idva:#x}')
json.dump([[hex(a), round(f, 2), s, hex(i)] for a, f, s, i in results],
          open(r'D:\tdsh\wow\tools\exp_pairs.json', 'w'), indent=1)
print('saved exp_pairs.json')
