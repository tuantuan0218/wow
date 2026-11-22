# -*- coding: utf-8 -*-
# debug the L verifier: stage failure histogram + relaxed checks
import ctypes, ctypes.wintypes as wt, struct, json, time, collections
import numpy as np

PID = 6008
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

cands = json.load(open(r'D:\tdsh\wow\tools\l_live_prefilter.json')) if False else None

# re-prefilter quickly but keep addresses (same as before, limited regions sample)
regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

PTR_LO, PTR_HI = 0x100000000, 0x800000000000
CHUNK = 16 * 1024 * 1024
cands = []
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        if len(arr) < 20:
            off += n; continue
        limit = len(arr) - 8
        top = arr[5:]; base_ = arr[6:]; g = arr[7:]; ci = arr[8:]
        m = (base_[:limit] > PTR_LO) & (base_[:limit] < PTR_HI) \
            & (top[:limit] >= base_[:limit]) & (top[:limit] - base_[:limit] < 0x200000) \
            & (g[:limit] > PTR_LO) & (g[:limit] < PTR_HI) \
            & (ci[:limit] > PTR_LO) & (ci[:limit] < PTR_HI)
        for k in np.nonzero(m)[0][:4000]:
            cands.append(base + off + int(k) * 8)
        off += n
print('cands:', len(cands), flush=True)

fails = collections.Counter()
examples = {}
for P in cands[:200000]:
    L = rd(P, 0xe0)
    if len(L) < 0xe0:
        fails['readL'] += 1; continue
    top, base_, g, ci = struct.unpack_from('<QQQQ', L, 0x28)
    cib = rd(ci, 0x10)
    if len(cib) < 0x10:
        fails['readCI'] += 1; continue
    func = struct.unpack_from('<Q', cib, 8)[0]
    if not (base_ - 0x3000 <= func <= top + 0x3000):
        fails['func_range'] += 1
        examples.setdefault('func_range', (P, base_, top, func))
        continue
    fb = rd(func, 0x18)
    if len(fb) < 0x18:
        fails['readFunc'] += 1; continue
    tt_byte = fb[8]
    if tt_byte != 6:
        fails['tt!=6 got %d' % tt_byte] += 1
        examples.setdefault('tt', (P, func, fb.hex()))
        continue
    fails['PASS'] += 1
    print('PASS L @%s' % hex(P))
print(fails.most_common(15))
for k, v in examples.items():
    print(k, [hex(x) if isinstance(x, int) else x for x in v])
