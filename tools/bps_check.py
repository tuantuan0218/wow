# -*- coding: utf-8 -*-
# bps_check.py — 读 _G.BPS（BuffProbe 状态表）
# 关键：BPS 表在 GLOW 全局表里唯一，但游戏内已有同名垃圾键——用「st 字段」判别我们的表
import ctypes, struct, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 45636
h = k32.OpenProcess(0x0410, False, PID)
psapi = ctypes.WinDLL('psapi')


class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]


mods = (ctypes.c_void_p * 2048)()
need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll


def rda(va, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def qva(va, off=0):
    d = rda(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0


def b1va(va, off=0):
    d = rda(va + off, 1)
    return d[0] if d else 0


def cstr(va, maxn=64):
    raw = rda(va, maxn)
    return raw.split(b'\x00')[0].decode('utf-8', 'replace')


def read_table(tbl):
    """读出 Lua 表的所有 k/v（string 键 + number 值）"""
    out = {}
    arr = qva(tbl, 0x20)   # array 部分
    # hash 部分 @ +0x28
    tnode = qva(tbl, 0x28)
    if not tnode:
        return out
    for j in range(64):
        nk = tnode + j * 48
        k2 = qva(nk, 24)
        if not (0x100000000 < k2 < 0x800000000000):
            continue
        ktt = b1va(k2, 0x10)
        if ktt not in (4, 20):
            continue
        nm = cstr(k2 + 0x20)
        val = qva(nk, 0)
        tt = b1va(nk, 8)
        if tt == 3:
            num = struct.unpack('<d', struct.pack('<Q', val))[0]
            out[nm] = round(num, 1)
        elif tt == 4:
            out[nm] = cstr(val + 0x20)
        else:
            out[nm] = f'raw(tt={tt})'
    return out


L = qva(BASE + 0x7ff1878)
if not (0x100000000 < L < 0x800000000000):
    print('L 无效')
    sys.exit(1)
gt = qva(L, 0x90)
node = qva(gt, 0x28)
found = []
for i in range(1 << 18):
    nk = node + i * 48
    kptr = qva(nk, 24)
    if not (0x100000000 < kptr < 0x800000000000):
        continue
    if b1va(kptr, 0x10) not in (4, 20):
        continue
    if cstr(kptr + 0x20) == 'BPS':
        tbl = qva(nk, 0)
        if b1va(tbl, 0x10) == 5:
            found.append(tbl)
if not found:
    print('BPS 未找到')
    sys.exit(1)
print(f'BPS 表 x{len(found)}:')
for tbl in found:
    d = read_table(tbl)
    # 我们的表必有 st 字段
    if 'st' in d:
        print(f'  ★ 我们的表 @ {tbl:#x}:')
        for k in sorted(d):
            print(f'    {k} = {d[k]}')
    else:
        print(f'  （非本插件 @ {tbl:#x} 键={list(d)[:4]}）')
