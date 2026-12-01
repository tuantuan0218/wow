# -*- coding: utf-8 -*-
# _deep_raw.py — 原始字节 hexdump + 线性解码（判定花指令重叠真伪）
import ctypes, ctypes.wintypes as wt, struct, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone
PID = int(sys.argv[1]); RVA = int(sys.argv[2], 16); SIZE = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x100
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
va = BASE + RVA
data = rd(va, SIZE)
print('RVA 0x%x  VA 0x%x  (%d bytes)' % (RVA, va, len(data)))
for i in range(0, len(data), 16):
    bs = data[i:i + 16]
    print('  %04x  %-47s  %s' % (i, bs.hex(' '),
                                 ''.join(chr(c) if 32 <= c < 127 else '.' for c in bs)))
print('\n-- 线性解码 --')
for g in md.disasm(data, va):
    off = g.address - va
    bs = data[off:off + g.size]
    print('  %04x  %-30s  %-12s %s' % (off, bs.hex(' '), g.mnemonic, g.op_str))
