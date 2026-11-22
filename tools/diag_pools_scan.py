# -*- coding: utf-8 -*-
# diag_pools_scan.py - 只读诊断：全堆扫 KNOWN spellId，打印所有聚簇（定位真活跃池用）
# 用法: python diag_pools_scan.py [pid]
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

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

PID = int(sys.argv[1]) if len(sys.argv) > 1 else find_wow_pid()
KNOWN = {1006: '心灵之火', 2791: '真言术：韧', 14818: '神圣之灵', 15473: '暗影形态',
         20762: '灵魂石复活', 429959: '精神饱满', 1248406: '进食充分',
         589: '暗言术：痛', 2944: '瘟疫', 15286: '吸血鬼的拥抱'}
ID_VALS = sorted(KNOWN.keys())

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

t0 = time.time()
hits = []
for base, size in regions_all():
    off = 0
    while off < size:
        n = min(16 * 1024 * 1024, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 4) * 4
        arr = np.frombuffer(data[:cnt], dtype='<u4')
        for sid in ID_VALS:
            idx = np.nonzero(arr == sid)[0]
            for k in idx:
                hits.append((base + off + int(k) * 4, sid))
        off += n
hits.sort()
print(f'pid={PID} total hits={len(hits)} scan={time.time()-t0:.1f}s')

# 聚簇：间隔<=0x400 归一簇；打印每簇的 (相对偏移差, spellId) 序列
clusters = []
cur = [hits[0]]
for a, sid in hits[1:]:
    if a - cur[-1][0] <= 0x400:
        cur.append((a, sid))
    else:
        clusters.append(cur); cur = [(a, sid)]
clusters.append(cur)

print(f'clusters={len(clusters)}')
for cl in clusters:
    if len(cl) < 2:
        continue
    addrs = [a for a, _ in cl]
    gaps = [addrs[i+1] - addrs[i] for i in range(len(addrs)-1)]
    ids = [sid for _, sid in cl]
    nids = len(set(ids))
    eq8 = all(g == 8 for g in gaps)
    tag = 'EQ8' if eq8 else ('MIXGAP' if len(set(gaps)) > 1 else f'GAP{gaps[0]}')
    desc = ' '.join(f'+{g:#x}:{KNOWN.get(s,s)}' for g, s in zip([0]+gaps, ids))
    print(f'[{tag}] n={len(cl)} distinct={nids} base={hex(addrs[0])} {desc}')
