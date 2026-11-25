# -*- coding: utf-8 -*-
# _exp9_walk.py — 走 l_gt 找指定闭包（strlen 等）
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0
def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None
L = None
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    cand = q(BASE + rva)
    if 0x100000000 < cand < 0x800000000000:
        gt = q(cand + 0x90)
        if 0x100000000 < gt < 0x800000000000 and b1(gt + 0x10) == 5:
            L = cand; break
assert L, 'L 未找到'
gt = q(L + 0x90); node = q(gt, 0x28)
names = [n.encode() for n in sys.argv[2:]]
found = {}
for i in range(1 << 18):
    nk = node + i * 48
    kptr = q(nk, 24)
    if not (0x100000000 < kptr < 0x800000000000): continue
    if b1(kptr + 0x10) not in (4, 20): continue
    nb = rd(kptr + 0x20, 32).split(b'\x00')[0]
    if nb not in names: continue
    if b1(nk + 8) != 6: continue
    v = q(nk, 0)
    found.setdefault(nb, set()).add((v, q(v, 0x30), b1(v, 0x13)))
for nm in names:
    lst = sorted(found.get(nm, []))
    s = ', '.join(f'clo={v:#x} cf_rva={c-BASE:#x} nup={n}' for v, c, n in lst) or '(无)'
    print(f'{nm.decode()}: {s}')
