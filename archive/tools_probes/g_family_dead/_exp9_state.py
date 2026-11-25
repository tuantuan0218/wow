# -*- coding: utf-8 -*-
# _exp9_state.py — GetGameTime 隔离实验前置状态检查
# 用法: python _exp9_state.py <pid>
import ctypes, ctypes.wintypes as wt, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
print(f'BASE = {BASE:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None

L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
L = None
for rva in L_ANCHOR_RVAS:
    cand = q(BASE + rva)
    if not (0x100000000 < cand < 0x800000000000):
        continue
    gt = q(cand + 0x90)
    if 0x100000000 < gt < 0x800000000000 and b1(gt + 0x10) == 5:
        L = cand; break
assert L, 'L 未找到（角色未进世界？）'
print(f'L = {L:#x}')

def walk_gt(name):
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = []
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        if rd(kptr + 0x20, 32).split(b'\x00')[0] != name:
            continue
        if b1(nk + 8) != 6:
            continue
        v = q(nk, 0)
        res.append((v, q(v, 0x30)))
    return res

for nm in (b'FlashTapDriverDB', b'CastSpellByID', b'GetGameTime', b'strfind', b'GetSpellCooldown'):
    got = walk_gt(nm)
    s = ', '.join(f'clo={v:#x} cf_rva={c - BASE:#x}' for v, c in got) or '(无)'
    print(f'{nm.decode():20s} ×{len(got)}: {s}')

# secure gate 读数
sec = q(L + 0xE0)
v0 = q(sec) if sec else None
print(f'sec_ctx={sec:#x} [sec+0]={v0:#x}' if sec else 'sec_ctx 空')
