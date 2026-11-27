# -*- coding: utf-8 -*-
# buffprobe_check.py — 读 _G.BuffProbeState（BuffProbe 插件状态表）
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


def rd_rva(rva, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(BASE + rva), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def q_rva(rva):
    d = rd_rva(rva, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0


def qva(va, off=0):
    buf = ctypes.create_string_buffer(8)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va + off), buf, 8, ctypes.byref(got)):
        return struct.unpack('<Q', buf.raw)[0]
    return 0


def b1va(va, off=0):
    buf = ctypes.create_string_buffer(1)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va + off), buf, 1, ctypes.byref(got)):
        return buf.raw[0]
    return 0


L = q_rva(0x7ff1878)
if not (0x100000000 < L < 0x800000000000):
    print(f'L 无效（不在世界？）: {L:#x}')
    sys.exit(1)
gt = qva(L, 0x90)
node = qva(gt, 0x28)
for i in range(1 << 18):
    nk = node + i * 48
    kptr = qva(nk, 24)
    if not (0x100000000 < kptr < 0x800000000000):
        continue
    if b1va(kptr, 0x10) not in (4, 20):
        continue
    buf = ctypes.create_string_buffer(32)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(kptr + 0x20), buf, 32, ctypes.byref(got))
    if buf.raw.split(b'\x00')[0] == b'BuffProbeState':
        found = qva(nk, 0)
        print(f'BuffProbeState @ {found:#x} tt={b1va(found, 0x10)}')
        tnode = qva(found, 0x28)
        for j in range(16):
            nk2 = tnode + j * 48
            k2 = qva(nk2, 24)
            if not (0x100000000 < k2 < 0x800000000000):
                continue
            if b1va(k2, 0x10) != 4:
                continue
            b2 = ctypes.create_string_buffer(16)
            k32.ReadProcessMemory(h, ctypes.c_void_p(k2 + 0x20), b2, 16, ctypes.byref(got))
            nm = b2.raw.split(b'\x00')[0].decode('utf-8', 'replace')
            val = qva(nk2, 0)
            tt = b1va(nk2, 8)
            if tt == 3:
                num = struct.unpack('<d', struct.pack('<Q', val))[0]
                print(f'  {nm} = {num:.1f}')
        break
else:
    print('BuffProbeState 未找到（插件未加载？）')
