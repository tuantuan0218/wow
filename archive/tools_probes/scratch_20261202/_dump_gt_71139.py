# -*- coding: utf-8 -*-
# l_gt 键名 dump：验证 walk 的名字解码在 71139 上是否可信
import ctypes, ctypes.wintypes as wt, struct, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 22496
L = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x271d2c44208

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

gt = q(L + 0x90)
print(f'l_gt={gt:#x}  tt@0x10={rd(gt+0x10,1)}')
ls = rd(gt + 0x13, 1)
n = 1 << ls[0] if ls else 0
print(f'lsizenode@0x13={ls}  槽数={n}')
node = q(gt + 0x28)
print(f'node={node:#x}')

# 一次读整个 node 数组（n=65536 → 3MB）
blk = rd(node, n * 48) if 0 < n <= 1 << 20 else b''
print(f'node 数组读得 {len(blk)//48} 槽')

shown = 0
names = []
for i in range(len(blk) // 48):
    off = i * 48
    val = blk[off:off+24]
    key = blk[off+24:off+48]
    kv = struct.unpack_from('<Q', key, 0)[0]
    ktt = key[8]
    if ktt not in (4, 20) or not (0x100000000 < kv < 0x800000000000):
        continue
    lnb = rd(kv + 0x18, 8)
    if len(lnb) < 8:
        continue
    ln = struct.unpack('<Q', lnb)[0]
    if not (0 < ln < 128):
        continue
    data = rd(kv + 0x20, ln)
    vtt = val[8]
    try:
        nm = data.decode('ascii')
    except Exception:
        nm = repr(data)
    names.append((nm, vtt, kv))
    if shown < 60:
        print(f'[{i:6d}] key={nm!r} ktt={ktt} val_tt={vtt}')
        shown += 1
print(f'--- 总有效键 {len(names)}')
hit = [x for x in names if x[0] in ('print', 'strfind', 'CastSpellByID', 'RunScript', 'GetTime', 'UnitHealth', 'forceinsecure')]
print('目标键命中:', hit)
