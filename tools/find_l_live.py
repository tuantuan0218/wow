# -*- coding: utf-8 -*-
# Find live lua_State with validated Blizzard-VM layout:
#   L+0x28=top L+0x30=base L+0x38=l_G L+0x40=ci L+0xd0=errnode
#   ci+8=func (TValue*, tt==6), registry = G+0xb8
import ctypes, ctypes.wintypes as wt, struct, json, time
import numpy as np

PID = 6008
BASE = 0x7ff7c5a80000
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
print('regions:', len(regions), flush=True)

PTR_LO, PTR_HI = 0x100000000, 0x800000000000
CHUNK = 16 * 1024 * 1024
cands = []
t0 = time.time()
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
        top = arr[5:]; base_ = arr[6:]
        g = arr[7:]; ci = arr[8:]
        limit = len(arr) - 8
        m = (base_[:limit] > PTR_LO) & (base_[:limit] < PTR_HI) \
            & (top[:limit] >= base_[:limit]) & (top[:limit] - base_[:limit] < 0x200000) \
            & (g[:limit] > PTR_LO) & (g[:limit] < PTR_HI) \
            & (ci[:limit] > PTR_LO) & (ci[:limit] < PTR_HI)
        idx = np.nonzero(m)[0]
        for k in idx[:4000]:
            cands.append(base + off + int(k) * 8)
        off += n
print('prefilter candidates: %d (%.0fs)' % (len(cands), time.time() - t0), flush=True)

# verify: read L[0xe0]; ci->func = [ci+8]; func TValue tt==6; G+0xb8 registry ptr
found = []
for P in cands:
    L = rd(P, 0xe0)
    if len(L) < 0xe0: continue
    top, base_, g, ci = struct.unpack_from('<QQQQ', L, 0x28)
    if not (base_ <= top): continue
    cib = rd(ci, 0x10)
    if len(cib) < 0x10: continue
    func = struct.unpack_from('<Q', cib, 8)[0]
    if not (base_ - 0x2000 <= func <= top + 0x2000): continue
    fb = rd(func, 0x18)
    if len(fb) < 0x18: continue
    tt = struct.unpack_from('<i', fb, 8)[0]
    if tt != 6: continue
    gb = rd(g, 0xc0)
    if len(gb) < 0xc0: continue
    reg = struct.unpack_from('<Q', gb, 0xb8)[0]
    if not (PTR_LO < reg < PTR_HI): continue
    rb = rd(reg, 0x18)
    if len(rb) < 0x18: continue
    rtt = struct.unpack_from('<i', rb, 8)[0]
    found.append({'L': hex(P), 'top': hex(top), 'base': hex(base_), 'G': hex(g),
                  'ci': hex(ci), 'func': hex(func), 'registry': hex(reg),
                  'reg_tt': rtt, 'stack_used': top - base_})
    print('L FOUND @%s top-base=0x%x reg_tt=%d' % (hex(P), top - base_, rtt), flush=True)

json.dump(found, open(r'D:\tdsh\wow\tools\l_live.json', 'w'), indent=1)
print('total L: %d -> l_live.json' % len(found))
