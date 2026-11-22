# -*- coding: utf-8 -*-
# scan RAM for CClosure objects: tt byte @+0x10 == 6, c.f @+0x30 in .text,
# env @+0x20 pointer. Group by env table.
import ctypes, ctypes.wintypes as wt, struct, json, time, collections
import numpy as np

PID = int(__import__('sys').argv[1]) if len(__import__('sys').argv) > 1 else 32828
import sys as _sys
if len(_sys.argv) > 2:
    BASE = int(_sys.argv[2], 16)
else:
    lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
    BASE = int(lc['base'], 16)
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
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
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

CHUNK = 16 * 1024 * 1024
closures = collections.defaultdict(list)
t0 = time.time()
n = 0
for base, size in regions:
    off = 0
    while off < size:
        nch = min(CHUNK, size - off)
        data = rd(base + off, nch)
        if not data:
            off += nch; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        u8 = np.frombuffer(data[:cnt], dtype='u1')
        # tt byte at offset 0x10 of each 8-aligned candidate: byte index k*8+0x10
        cand = np.nonzero(u8[0x10::8] == 6)[0]
        cf_arr = arr[6:]   # arr[k+6] = +0x30
        env_arr = arr[4:]  # arr[k+4] = +0x20
        limit = len(arr) - 7
        for k in cand:
            if k >= limit: continue
            cf = int(cf_arr[k])
            if not (TEXT_LO <= cf <= TEXT_HI): continue
            env = int(env_arr[k])
            closures[env].append((base + off + int(k) * 8, cf))
            n += 1
        off += nch
print('closures: %d (%.0fs), env groups: %d' % (n, time.time() - t0, len(closures)), flush=True)
top = sorted(closures.items(), key=lambda kv: -len(kv[1]))[:10]
out = []
for env, lst in top:
    print('env=%s count=%d' % (hex(env), len(lst)))
    # verify env is a table (tt=5)
    tt = rd(env + 0x10, 1) if 0x100000000 < env < 0x800000000000 else None
    is_table = tt and tt[0] == 5
    print('   env table?', bool(is_table))
    out.append({'env': hex(env), 'count': len(lst), 'is_table': bool(is_table),
                'sample_cf': [hex(cf - BASE) for _, cf in lst[:5]]})
json.dump(out, open(r'D:\tdsh\wow\tools\closure_groups.json', 'w'), indent=1)
print('saved closure_groups.json')
