# -*- coding: utf-8 -*-
# pdata_lookup.py — 查 rva 所在 .pdata 函数边界
# 用法：python pdata_lookup.py <pid> <rva_hex> [rva_hex...]
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll
BASE = module_base()
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
d = rd(BASE + 0x87a1000, 0x284db4)
funcs = []
for i in range(len(d) // 12):
    b, e, _ = struct.unpack_from('<III', d, i * 12)
    funcs.append((b, e))
funcs.sort()
for arg in sys.argv[2:]:
    rva = int(arg, 16)
    hit = None
    for b, e in funcs:
        if b <= rva < e:
            hit = (b, e)
            break
    if hit:
        print(f'rva {rva:#x} -> 函数 {hit[0]:#x}..{hit[1]:#x} (size {hit[1]-hit[0]:#x})')
    else:
        print(f'rva {rva:#x} -> 未命中 .pdata')
