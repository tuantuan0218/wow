# -*- coding: utf-8 -*-
# xref_e9.py — 扫 e9 rel32 (jmp) 引用
# 用法：python xref_e9.py <pid> <rva_hex>
import ctypes, struct, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]); TARGET = int(sys.argv[2], 16)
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
hits = []
for off in range(0x1000, 0x44d72ec, 0x1000000):
    chunk = rd(BASE + off, min(0x1000000, 0x44d72ec - off))
    if not chunk:
        continue
    arr = np.frombuffer(chunk, dtype=np.uint8)
    for i in np.nonzero(arr == 0xe9)[0]:
        rel = struct.unpack_from('<i', chunk, i + 1)[0]
        if off + i + 5 + rel == TARGET:
            hits.append(off + i)
print(f'e9 jmp 引用 ({len(hits)}):')
for a in hits:
    print(f'  {a:#x}')
