# -*- coding: utf-8 -*-
# delta3_scan.py - 三连差分找 expiration：float 值连续两轮 Δ==2.0(±0.05) 的字段
import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

PID = 22312
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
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
print(f'regions: {len(regions)}, {sum(s for _,s in regions)/2**20:.0f} MB', flush=True)

CH = 16 * 1024 * 1024
LO, HI = np.uint64(1150000000), np.uint64(1300000000)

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
            m = (arr >= LO) & (arr <= HI)
            idx = np.nonzero(m)[0]
            if len(idx):
                addrs.append(base + off + idx * 4)
                vals.append(arr[idx])
            off += n
    if not addrs:
        return np.array([], dtype=np.uint64), np.array([], dtype=np.uint64)
    return np.concatenate(addrs), np.concatenate(vals)

def paired(a1, v1, a2, v2):
    """同地址配对，返回 (addr, old_f32_bits_u32, new_f32_bits_u32)，Δf∈[1.9,2.1]"""
    order = np.argsort(a1)
    a1s, v1s = a1[order], v1[order]
    pos = np.searchsorted(a1s, a2)
    ok = pos < len(a1s)
    posc = np.clip(pos, 0, max(len(a1s) - 1, 0))
    same = ok & (a1s[posc] == a2)
    va = a2[same].astype(np.uint64)
    old = v1s[posc[same]].astype(np.uint32)
    new = v2[same].astype(np.uint32)
    of = np.frombuffer(old.tobytes(), dtype='<f4').astype(np.float64)
    nf = np.frombuffer(new.tobytes(), dtype='<f4').astype(np.float64)
    df = nf - of
    m = (df > 1.9) & (df < 2.1)
    return va[m], old[m], new[m]

t0 = time.time()
a1, v1 = pass_scan()
print(f'pass1: {len(a1)} ({time.time()-t0:.0f}s)', flush=True)
time.sleep(2)
a2, v2 = pass_scan()
va2, o2, n2 = paired(a1, v1, a2, v2)
print(f'delta round1: {len(va2)}', flush=True)
del a1, v1, a2, v2
time.sleep(2)
a3, v3 = pass_scan()
va3, o3, n3 = paired(va2, o2.astype(np.uint64), a3, v3)
print(f'delta round2 (triple-confirmed): {len(va3)}', flush=True)

va3s = np.sort(va3)
clusters = []
if len(va3s):
    start = prev = int(va3s[0]); cnt = 1
    for x in va3s[1:]:
        x = int(x)
        if x - prev < 0x800:
            prev = x; cnt += 1
        else:
            clusters.append((start, prev, cnt)); start = prev = x; cnt = 1
    clusters.append((start, prev, cnt))
clusters.sort(key=lambda c: -c[2])
print('top clusters:')
for s, e, c in clusters[:12]:
    print(f'  {s:#x} .. {e:#x} ({c})')
json.dump([[hex(s), hex(e), c] for s, e, c in clusters[:30]],
          open(r'D:\tdsh\wow\tools\delta3_clusters.json', 'w'), indent=1)
np.save(r'D:\tdsh\wow\tools\delta3_hits.npy', va3s)
print('saved')
