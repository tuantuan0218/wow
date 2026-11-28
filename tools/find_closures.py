# -*- coding: utf-8 -*-
# _find_closures.py — 用 flash_tap.py 的模块级基础设施走查 gt 表拿闭包地址
# flash_tap.py 是 argv 驱动的脚本，不能 import——这里复制其 find_L/walk_gt_all
# 最小实现（与 _errcode_e2e.py 同款样板）。
# 用法: python -I _find_closures.py <pid> <name1> [name2 ...]
import ctypes, ctypes.wintypes as wt, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
NAMES = sys.argv[2:]

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'


def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    assert mods[0], 'EnumProcessModulesEx 空——进程已死？'
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll


BASE = module_base()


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


L_ANCHOR_RVAS = (0x7ff1878,)   # build_anchors 1.60.1.71139 L_slots_main_vm/login_vm
L = None
for rva in L_ANCHOR_RVAS:
    cand = q(BASE + rva)
    if not (0x100000000 < cand < 0x800000000000):
        continue
    gt = q(cand + 0x90)
    if not (0x100000000 < gt < 0x800000000000):
        continue
    if b1(gt + 0x10) == 5:
        L = cand
        break
print(f'[+] BASE={BASE:#x} L={L:#x}' if L else '[!] L 未找到（未进世界？）')
assert L, 'L 未找到'


def walk_gt_all(name):
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = []
    want = name if isinstance(name, bytes) else name.encode()
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        if nb.split(b'\x00')[0] != want:
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        res.append((vptr, q(vptr, 0x30)))
    return res


for nm in NAMES:
    for v, cf in walk_gt_all(nm):
        tt = b1(v + 0x10); isc = b1(v + 0x12); nup = b1(v + 0x13)
        in_img = BASE < cf < BASE + 0x10000000
        print(f'{nm}: closure={v:#x} cf={cf:#x} (rva {cf - BASE:#x}) tt={tt} isC={isc} nup={nup} in_image={in_img}')
