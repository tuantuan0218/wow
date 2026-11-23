# -*- coding: utf-8 -*-
# xref_scan.py — 找 e8 rel32 直呼某函数的全部调用点
# 用法：python xref_scan.py <pid> <target_rva_hex>
import ctypes, struct, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
TARGET = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()
print(f'BASE={BASE:#x}, target={TARGET:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

lo, hi = 0x1000, 0x44d7000
CH = 8 * 1024 * 1024
sites = []
off = lo
while off < hi:
    n = min(CH + 8, hi - off)
    chunk = rd(BASE + off, n)
    if chunk:
        arr = np.frombuffer(chunk[:len(chunk) - 5], dtype=np.uint8)
        # e9/e8 rel32: opcode e8 (call) or e9 (jmp)
        for op in (0xe8,):
            m = np.nonzero(arr == op)[0]
            for i in m:
                rel = struct.unpack_from('<i', chunk, i + 1)[0]
                if off + i + 5 + rel == TARGET:
                    sites.append(off + i)
    off += CH
print(f'e8 直呼 {TARGET:#x} 的调用点 = {len(sites)}')
for s in sites:
    print(f'  {s:#x}')
json_out = {'target': hex(TARGET), 'callers': [hex(s) for s in sites]}
import json
json.dump(json_out, open(r'D:\tdsh\wow\tools\xref_last.json', 'w'), indent=1)
