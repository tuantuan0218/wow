# -*- coding: utf-8 -*-
# find ALL global_State (registry TValue at G+0xb8: value=Table tt@+0x10==5,
# TValue tt byte at G+0xb8+8 == 5). main L = G - 0xe8. Check globals for print.
import ctypes, ctypes.wintypes as wt, struct, json, time
import numpy as np

import sys
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 32828
BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff7c5a80000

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

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

CHUNK = 16 * 1024 * 1024
t0 = time.time()
gs = []
# prefilter: find qword pairs where value V at A+0xb8, and tt byte at A+0xb8+8 == 5.
# scan per region with numpy: arr[k]==5 (tt) and arr[k-1] pointer -> A = addr+k*8-8-0xb8
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        idx = np.nonzero(arr == 5)[0]
        for k in idx:
            if k == 0: continue
            v = int(arr[k - 1])
            if not (0x100000000 < v < 0x800000000000): continue
            Gcand = base + off + int(k) * 8 - 8 - 0xb8
            if Gcand <= 0: continue
            # verify: table object tt
            tt = rd(v + 0x10, 1)
            if not tt or tt[0] != 5: continue
            # main L = G - 0xe8, verify
            Lc = Gcand - 0xe8
            Lb = rd(Lc, 0xe0)
            if len(Lb) < 0xe0: continue
            top, base_, g2, ci = struct.unpack_from('<QQQQ', Lb, 0x28)
            if g2 != Gcand: continue
            ok = lambda x: 0x100000000 < x < 0x800000000000
            if not (ok(top) and ok(base_) and ok(ci)): continue
            if not (base_ <= top and top - base_ < 0x200000): continue
            gs.append((Gcand, Lc))
        off += n
print('global_States: %d (%.0fs)' % (len(gs), time.time() - t0), flush=True)

def globals_node(G):
    reg = q(G + 0xb8)
    arr = q(reg + 0x20)
    glob = q(arr + 0x18)
    return q(glob + 0x28), glob

def has_name(node, name_b, cap=1 << 17):
    for i in range(cap):
        kval = q(node + i * 48 + 24)
        if not kval or not (0x100000000 < kval < 0x800000000000): continue
        tt = rd(kval + 0x10, 1)
        if not tt or tt[0] != 4: continue
        lnb = rd(kval + 0x18, 8)
        if len(lnb) < 8: continue
        ln = struct.unpack('<Q', lnb)[0]
        if ln != len(name_b): continue
        s = rd(kval + 0x20, ln + 1)
        if s[:ln] == name_b:
            return True
    return False

out = []
for Gcand, Lc in gs:
    node, glob = globals_node(Gcand)
    if not node:
        print('G=%s L=%s no node' % (hex(Gcand), hex(Lc)))
        continue
    hp = has_name(node, b'print')
    hu = has_name(node, b'UnitHealth')
    hr = has_name(node, b'RunScript')
    hm = has_name(node, b'RunMacro')
    print('G=%s L=%s print=%s UnitHealth=%s RunScript=%s RunMacro=%s' %
          (hex(Gcand), hex(Lc), hp, hu, hr, hm), flush=True)
    out.append({'G': hex(Gcand), 'L': hex(Lc), 'print': hp, 'UnitHealth': hu,
                'RunScript': hr, 'RunMacro': hm})
json.dump(out, open(r'D:\tdsh\wow\tools\all_vms.json', 'w'), indent=1)
print('saved all_vms.json')
