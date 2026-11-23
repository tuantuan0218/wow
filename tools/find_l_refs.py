# -*- coding: utf-8 -*-
# find_l_refs.py — 找加载指定 .data 全局的代码（rip 相对 mov）
import ctypes, struct, sys
import numpy as np
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = 35460
TARGETS = [0x65481b0, 0x65481e0, 0x828b6f8, 0x62ef4d8]
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)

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

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

md = Cs(CS_ARCH_X86, CS_MODE_64)
lo, hi = 0x1000, 0x44d72ec
CH = 8 * 1024 * 1024
off = lo
while off < hi:
    n = min(CH, hi - off)
    chunk = rd(BASE + off, n)
    if not chunk:
        off += n; continue
    for ins in md.disasm(chunk, off):
        if ins.mnemonic == 'mov' and '[rip' in ins.op_str:
            op = ins.op_str
            try:
                idx = op.index('[rip')
                disp_str = op[idx:].split(' ')[1].rstrip(']')
                disp = int(disp_str, 16) if disp_str.startswith('0x') else int(disp_str)
            except Exception:
                continue
            tgt = ins.address + ins.size + disp
            if tgt in TARGETS:
                print(f'{ins.address:#x}: {ins.mnemonic} {ins.op_str}   ; -> {tgt:#x}')
    off += n
