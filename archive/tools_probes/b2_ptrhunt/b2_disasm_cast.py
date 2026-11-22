# -*- coding: utf-8 -*-
# disassemble CastSpellByID_C: find function bounds from pdata, disasm whole fn
import ctypes, ctypes.wintypes as wt, struct, json, bisect
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = 6008
BASE = 0x7ff7c5a80000
ANCHOR_RVA = 0x2cb80fe

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

funcs = json.load(open(r'D:\tdsh\wow\tools\pdata_funcs.json'))
begins = [f[0] for f in funcs]
i = bisect.bisect_right(begins, ANCHOR_RVA) - 1
b, e, u = funcs[i]
print('function bounds: rva 0x%x - 0x%x (size 0x%x)' % (b, e, e - b))

code = rd(BASE + b, e - b)
md = Cs(CS_ARCH_X86, CS_MODE_64)
out = []
for ins in md.disasm(code, BASE + b):
    out.append('0x%08x: %-10s %s' % (ins.address - BASE, ins.mnemonic, ins.op_str))
print('\n'.join(out))
open(r'D:\tdsh\wow\tools\castspellbyid_disasm.txt', 'w').write('\n'.join(out))
print('saved castspellbyid_disasm.txt (%d instrs)' % len(out))
