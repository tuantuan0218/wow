# -*- coding: utf-8 -*-
# 验证新 L 槽 .data+0x7ff1878：读槽 → 走 gt 找 'CastSpellByID' → 读 c.f 算新 rva
import ctypes, ctypes.wintypes as wt, struct, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 22496
NEW_SLOT = 0x7ff1878
EXPECT_L = 0x271d2c44208   # find_l2 报的（上一轮 boot 的值，本 boot 应不同，只看结构）

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
assert h

class MI(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = wt.DWORD(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll

def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    b = rd(va, 8)
    return struct.unpack('<Q', b)[0] if len(b) == 8 else 0

L = q(BASE + NEW_SLOT)
print(f'新槽 .data+{NEW_SLOT:#x} = {L:#x}  堆指针={0x100000000 < L < 0x800000000000}')
assert 0x100000000 < L < 0x800000000000, '槽无效'

g = q(L + 0x38)
gt = q(L + 0x90)
print(f'g={g:#x}  l_gt={gt:#x}')

def walk_table(tbl, want: bytes):
    """Table: node@+0x28, lsizenode@+0x13（pbread 口径）；Node = val(24B)|key(24B) stride 48"""
    ls = rd(tbl + 0x13, 1)
    if not ls:
        return None
    n = 1 << ls[0]
    if not (1 <= n <= 1 << 21):
        return None
    node = q(tbl + 0x28)
    if not (0x100000000 < node < 0x800000000000):
        return None
    blk = rd(node, n * 48)
    for i in range(n):
        off = i * 48
        key = blk[off+24:off+48]
        if len(key) < 24:
            break
        kv = struct.unpack_from('<Q', key, 0)[0]
        ktt = key[8]
        if ktt != 4 or not (0x100000000 < kv < 0x800000000000):
            continue
        ln = struct.unpack_from('<Q', rd(kv + 0x18, 8), 0)[0]
        if ln != len(want):
            continue
        data = rd(kv + 0x20, ln)
        if data == want:
            val = blk[off:off+24]
            vv = struct.unpack('<Q', val[:8])[0]
            vtt = val[8]
            return vv, vtt
    return None

r = walk_table(gt, b'CastSpellByID')
if r is None:
    print('gt 里没有 CastSpellByID（glue VM 可能没有——试试 registry[2]）')
    reg = q(g + 0xb8)
    print(f'registry TValue = {reg:#x}')
    # registry array[1] = globals? 标准 5.1: registry 表本身在 G+0xb8 是 TValue 指向 registry 表
    rt = q(reg) if reg else 0
    if rt:
        arr = q(rt + 0x20)
        print(f'registry array[0] = {arr:#x}')
        for idx in range(3):
            v = q(rt + 0x20 + 24 * idx)
            t = rd(rt + 0x20 + 24 * idx + 8, 1)
            print(f'  registry[{idx}] tt={t} val={v:#x}')
            if t and t[0] == 5 and 0x100000000 < v < 0x800000000000:
                r2 = walk_table(v, b'CastSpellByID')
                if r2:
                    print(f'  -> 命中! tt={r2[1]} val={r2[0]:#x}')
                    r = r2
                    break
if r:
    vv, vtt = r
    print(f'CastSpellByID: tt={vtt} val={vv:#x}')
    if vtt == 6:
        cf = q(vv + 0x30)
        print(f'c.f = {cf:#x}  rva = {cf - BASE:#x}  （老值: 真身 0x2cb7bf0 / 安全版 0x6965e0）')
