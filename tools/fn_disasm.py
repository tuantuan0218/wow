# -*- coding: utf-8 -*-
# fn_disasm.py — 用 .pdata 找函数边界并整体反汇编
# 用法：python fn_disasm.py <pid> <rva_hex>
import ctypes, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
TARGET = int(sys.argv[2], 16)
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

# .pdata：RUNTIME_FUNCTION 数组 {BeginAddress, EndAddress, UnwindInfo}
d = rd(BASE + 0x87a1000, 0x284db4)
funcs = []
for i in range(len(d) // 12):
    b, e, _ = struct.unpack_from('<III', d, i * 12)
    funcs.append((b, e))
funcs.sort()
lo, hi = 0, len(funcs) - 1
start = None
for b, e in funcs:
    if b <= TARGET < e:
        start, end = b, e
        break
print(f'函数边界: {start:#x}..{end:#x} (size {end - start})')
code = rd(BASE + start, end - start)
n = 0
for ins in md.disasm(code, start):
    if ins.mnemonic == 'int3':
        break
    print(f'{ins.address:#x}: {ins.mnemonic} {ins.op_str}')
    n += 1
    if n > 400:
        print('... (截断)')
        break
