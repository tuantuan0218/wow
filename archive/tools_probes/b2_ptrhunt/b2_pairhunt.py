# -*- coding: utf-8 -*-
# B2 live round 2: find the API registration table via offset-pair pattern.
# CastSpellByName usage @rva 0x57ce550, CastSpellByID @0x57ce778 -> delta 0x228.
# If the runtime table stores 32-bit offsets (from some blob base), entries appear
# as u32 pairs (x, x+0x228) at some stride. Also try absolute-ptr variants and
# direct image-RVA u32 hits.
import ctypes, ctypes.wintypes as wt, struct, json, time, sys
import numpy as np

PID = 6008
BASE = 0x7ff7c5a80000
RVA_NAME, RVA_ID = 0x57ce550, 0x57ce778
DELTA = RVA_ID - RVA_NAME  # 0x228

k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08, 0x20, 0x40):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print('regions:', len(regions), flush=True)

CHUNK = 16 * 1024 * 1024
pat_rva32 = struct.pack('<I', RVA_ID)
pat_ptr77f = struct.pack('<Q', BASE + 0x57ce77f)
pat_ptr78d = struct.pack('<Q', BASE + 0x57ce78d)
hits32, hits77f, hits78d, pairs = [], [], [], []
STRIDES = (4, 8, 12, 16, 24, 32)

t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        i = data.find(pat_rva32)
        while i >= 0:
            hits32.append(base + off + i); i = data.find(pat_rva32, i + 1)
        i = data.find(pat_ptr77f)
        while i >= 0:
            hits77f.append(base + off + i); i = data.find(pat_ptr77f, i + 1)
        i = data.find(pat_ptr78d)
        while i >= 0:
            hits78d.append(base + off + i); i = data.find(pat_ptr78d, i + 1)
        # offset-pair scan (vectorized)
        cnt = (len(data) // 4) * 4
        if cnt >= 8:
            arr = np.frombuffer(data[:cnt], dtype='<u4')
            mask = (arr > 0x10000) & (arr < 0x6000000)
            for st in STRIDES:
                step = st // 4
                hit_idx = np.nonzero(mask[:-step] & (arr[step:] == arr[:-step] + DELTA))[0]
                for j in hit_idx[:2000]:
                    pairs.append((base + off + int(j) * 4, st, int(arr[j])))
        off += n
print('sweep %.1fs' % (time.time() - t0), flush=True)
print('rva32 hits:', [hex(x) for x in hits32[:20]], 'total', len(hits32))
print('ptr77f hits:', [hex(x) for x in hits77f[:10]])
print('ptr78d hits:', [hex(x) for x in hits78d[:10]])
print('offset-pairs:', len(pairs))
for p in pairs[:30]:
    print('  pair @%s stride=%d off32=0x%x' % (hex(p[0]), p[1], p[2]))
json.dump({'rva32': [hex(x) for x in hits32], 'ptr77f': [hex(x) for x in hits77f],
           'ptr78d': [hex(x) for x in hits78d],
           'pairs': [{'addr': hex(a), 'stride': s, 'off32': hex(o)} for a, s, o in pairs]},
          open(r'D:\tdsh\wow\tools\b2_pair_hits.json', 'w'), indent=1)
print('saved b2_pair_hits.json')
