# -*- coding: utf-8 -*-
# pool_probe.py - 活跃池/缓存池结构诊断
# 假设：活跃池 = 0x128 等距长数组（含大量空槽）；缓存池 = 零散记录对
# 验证方法：对每条 KNOWN-sid 记录，向 ±0x128 网格延伸，统计
#   合格槽位数 + 空槽位数（= 数组连续度）→ 段级评分
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

KNOWN = {1006, 2791, 14818, 15473, 20762, 429959, 1248406, 589, 2944, 15286}
ID_VALS = sorted(KNOWN)
SERIAL_MIN, SERIAL_MAX = 1000, 2**31 - 1
REC_STRIDE = 0x128
SEG = 1 << 20   # 1MB 段

def find_wow_pid():
    TH32CS_SNAPPROCESS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD),
                    ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                    ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_char * 260)]
    k = ctypes.WinDLL('kernel32')
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    ok = k.Process32First(snap, ctypes.byref(pe))
    while ok:
        if pe.szExeFile.decode(errors='ignore').lower() == 'wow.exe':
            k.CloseHandle(snap); return pe.th32ProcessID
        ok = k.Process32Next(snap, ctypes.byref(pe))
    k.CloseHandle(snap); return 0

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
PID = find_wow_pid()
h = k32.OpenProcess(0x0410, False, PID)
print(f'pid={PID}')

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

def classify(va):
    """0=非槽, 1=合格记录, 2=空槽"""
    d = rd(va, 0x20)
    if len(d) < 0x20:
        return 0
    u = struct.unpack('<8I', d)
    if u[0] == 0 and u[6] == 0:
        return 2
    if u[5] == 1 and SERIAL_MIN <= u[6] <= SERIAL_MAX and (u[1] != 0 or u[3] != 0):
        return 1
    return 0

def grid_len(va, max_slots=64):
    """向 ±0x128 网格延伸，返回 (总槽位, 合格记录数, 空槽数)"""
    slots = {}
    if classify(va) != 1:
        return (1, 1, 0)
    for k in range(1, max_slots + 1):
        nv = va + k * REC_STRIDE
        c = classify(nv)
        if c == 0: break
        slots[k] = c
        if len(slots) >= max_slots: break
    down = {}
    for k in range(1, max_slots + 1):
        nv = va - k * REC_STRIDE
        c = classify(nv)
        if c == 0: break
        down[k] = c
        if len(down) >= max_slots: break
    all_slots = {0: 1}
    all_slots.update(slots); all_slots.update(down)
    recs = sum(1 for c in all_slots.values() if c == 1)
    empt = sum(1 for c in all_slots.values() if c == 2)
    return (len(all_slots), recs, empt)

t0 = time.time()
hits = []
for base, size in regions_all():
    off = 0
    while off < size:
        n = min(16 * 1024 * 1024, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = max(0, (len(data) - 0x1C) // 4) * 4
        arr = np.frombuffer(data[:cnt], dtype='<u4')
        for sid in ID_VALS:
            idx = np.nonzero(arr == sid)[0]
            for k in idx:
                hits.append((base + off + int(k) * 4, sid))
        off += n
print(f'scan done {time.time()-t0:.0f}s, raw hits={len(hits)}')
json.dump([[hex(a), s] for a, s in hits], open('pool_raw_hits.json', 'w'))

# 记录形状过滤
recs = []
for va, sid in hits:
    if classify(va) == 1:
        recs.append((va, sid))
print(f'shape-ok records={len(recs)}')

# 按段分组
segs = {}
for va, sid in recs:
    segs.setdefault(va // SEG, []).append((va, sid))

print(f'\n{"段":>14}  记录数  网格长度统计（每条记录的连续度）')
for seg in sorted(segs):
    lst = segs[seg]
    lens = []
    for va, sid in lst:
        total, r, e = grid_len(va)
        lens.append(total)
    lens.sort(reverse=True)
    print(f'{seg*SEG:#14x}  {len(lst):3d}条  max网格={lens[0]:3d}  全部={lens}')

# 详情：每段的 sid 分布 + 每条记录完整 shape
print('\n--- 段详情 ---')
from collections import Counter
detail = []
for seg in sorted(segs):
    lst = segs[seg]
    c = Counter(sid for _, sid in lst)
    print(f'{seg*SEG:#x}: {dict(c)}')
    for va, sid in sorted(lst):
        d = rd(va, 0x20)
        u = struct.unpack('<8I', d) if len(d) >= 0x20 else (0,)*8
        total, r, e = grid_len(va)
        row = {'va': hex(va), 'sid': sid, 'u': [hex(x) for x in u], 'grid': total}
        detail.append(row)
        print(f'  {va:#x} sid={sid:6d} grid={total:3d} u=' +
              ' '.join(f'{x:x}' for x in u))
json.dump(detail, open('pool_shape.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
