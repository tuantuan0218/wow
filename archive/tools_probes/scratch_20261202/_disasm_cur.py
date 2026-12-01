# -*- coding: utf-8 -*-
# _disasm_cur.py — 反汇编当前游戏进程的 rva 函数（pdata 边界）
# 用法: python _disasm_cur.py <pid> <rva_hex> [maxlines]
import ctypes, ctypes.wintypes as wt, struct, json, bisect, sys, os
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = int(sys.argv[1])
RVA = int(sys.argv[2], 16)
maxl = int(sys.argv[3]) if len(sys.argv) > 3 else 80
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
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
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

funcs = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pdata_funcs.json')))
begins = [f[0] for f in funcs]
md = Cs(CS_ARCH_X86, CS_MODE_64)

i = bisect.bisect_right(begins, RVA) - 1
b, e, u = funcs[i]
print(f'fn rva 0x{b:x}-0x{e:x} size 0x{e-b:x}')
code = rd(BASE + b, e - b)
n = 0
for ins in md.disasm(code, BASE + b):
    print(f'0x{ins.address - BASE:08x}: {ins.mnemonic:10s} {ins.op_str}')
    n += 1
    if n >= maxl:
        break
