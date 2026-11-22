# -*- coding: utf-8 -*-
# disasm arbitrary rva function by pdata bounds; usage: b2_disasm_fn.py <rva_hex> [maxlines]
import ctypes, ctypes.wintypes as wt, struct, json, bisect, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = 6008
BASE = 0x7ff7c5a80000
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
md = Cs(CS_ARCH_X86, CS_MODE_64)

anchor = int(sys.argv[1], 16)
maxl = int(sys.argv[2]) if len(sys.argv) > 2 else 200
i = bisect.bisect_right(begins, anchor) - 1
b, e, u = funcs[i]
print('fn rva 0x%x-0x%x size 0x%x' % (b, e, e - b))
code = rd(BASE + b, e - b)
n = 0
for ins in md.disasm(code, BASE + b):
    print('0x%08x: %-10s %s' % (ins.address - BASE, ins.mnemonic, ins.op_str))
    n += 1
    if n >= maxl:
        break
