# -*- coding: utf-8 -*-
# l_gt.py — 走查两个 L 的候选 globals 表，确认哪个是游戏主 VM
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = 35460
LS = [0x21ea15a52c8, 0x21f076e2398]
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

def walk_table(tbl, want):
    """val-first Node 走查，返回 found dict"""
    node = q(tbl, 0x28)
    arr = q(tbl, 0x20)
    if not (0x100000000 < node < 0x800000000000):
        return None
    found = {}
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        nz = nb.split(b'\x00')[0]
        if not nz:
            continue
        if nz in want:
            found[nz.decode()] = hex(q(nk, 0))
    return found

WANT = {b'UnitHealth', b'CastSpellByID', b'GetTime', b'strfind'}
for L in LS:
    for off in (0x90, 0x98, 0x88, 0xb8):
        cand = q(L, off)
        if not (0x100000000 < cand < 0x800000000000):
            continue
        tt = b1(cand + 0x10)
        print(f'L={L:#x} +{off:#x} -> {cand:#x} tt={tt}', flush=True)
        if tt != 5:
            continue
        f = walk_table(cand, WANT)
        if f:
            print(f'  *** L={L:#x} gt@+{off:#x} 命中: {f}')
    print()
