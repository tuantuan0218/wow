# -*- coding: utf-8 -*-
# gt_closures.py — 走查 globals 表拿 API 闭包地址（本进程）
import ctypes, struct, sys, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = 35460
L = 0x21ea15a52c8
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

gt = q(L, 0x90)
print(f'gt = {gt:#x}')
WANT = {b'UnitHealth', b'strfind', b'CastSpell', b'CastSpellByID', b'RunScript',
        b'GetTime', b'GetSpellBookItemName', b'UseAction', b'UnitCastingInfo'}
node = q(gt, 0x28)
res = {}
for i in range(1 << 18):
    nk = node + i * 48
    kptr = q(nk, 24)
    if not (0x100000000 < kptr < 0x800000000000):
        continue
    if b1(kptr + 0x10) not in (4, 20):
        continue
    nb = rd(kptr + 0x20, 32)
    nz = nb.split(b'\x00')[0]
    if not nz or nz not in WANT:
        continue
    vptr = q(nk, 0)
    if b1(nk + 8) != 6:
        print(f'{nz}: 非函数 tt={b1(nk+8)}')
        continue
    cf = q(vptr, 0x30)
    res[nz.decode()] = {'closure': hex(vptr), 'cf': hex(cf)}
    print(f'{nz.decode():24s} closure={vptr:#x} cf={cf:#x}')
json.dump(res, open(r'D:\tdsh\wow\tools\gt_closures.json', 'w'), indent=1)
print('saved gt_closures.json')
