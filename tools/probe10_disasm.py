# -*- coding: utf-8 -*-
# disasm around captured return addresses (live, decrypted pages) via capstone
import ctypes, ctypes.wintypes as wt, struct, json, sys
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

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

addrs = []
if len(sys.argv) > 1:
    addrs = [int(x, 16) for x in sys.argv[1:]]
else:
    j = json.load(open(r'D:\tdsh\wow\tools\probe10_stacks.json'))
    addrs = [int(a, 16) for a, c in j['top'][:20]]

for a in addrs:
    start = a - 0x30
    code = rd(start, 0x60)
    if not code:
        print('rva 0x%08x: UNREADABLE' % (a - BASE)); continue
    print('--- rva 0x%08x (ret addr, call site at -5?) ---' % (a - BASE))
    for ins in md.disasm(code, start):
        mark = ' <==' if ins.address == a else ''
        print('  0x%08x: %-10s %s%s' % (ins.address - BASE, ins.mnemonic, ins.op_str, mark))
        if ins.address > a + 4:
            break
