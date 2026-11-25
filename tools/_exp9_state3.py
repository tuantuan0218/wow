# -*- coding: utf-8 -*-
# _exp9_state3.py — 闭包重建排除检查：strfind/GetGameTime 闭包地址 vs state
import ctypes, struct, sys, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
st = json.load(open('flash_tap_state.json'))
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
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

# L 锚重验
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    cand = q(BASE + rva)
    mark = '  == state.L' if cand == st['L'] else ''
    print(f'anchor rva {rva:#x} -> {cand:#x}{mark}')
L = st['L']
gt = q(L + 0x90)
node = q(gt, 0x28)
for name in (b'strfind', b'GetGameTime'):
    hits = []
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
        hits.append((v, q(v, 0x30)))
    s = ', '.join(f'clo={v:#x} cf_rva={c - BASE:#x}' for v, c in hits) or '(无)'
    print(f'{name.decode()}: {s}')
cur = q(st['tap_closure'] + 0x30)
print(f"tap_closure={st['tap_closure']:#x} 现c.f_rva={cur - BASE:#x} orig_rva={st['orig_cf'] - BASE:#x}")
