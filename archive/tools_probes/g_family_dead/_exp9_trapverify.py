# -*- coding: utf-8 -*-
# _exp9_trapverify.py — 用 capstone 真实指令边界验证 GetGameTime 的 trap 位置，
# 并对比「字节级误判」与「指令级真判」的差异，给产线判据定形态
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, n):
    b = ctypes.create_string_buffer(n); g = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n, ctypes.byref(g)):
        return b.raw[:g.value]
    return b''
md = Cs(CS_ARCH_X86, CS_MODE_64)

print('=== 1) crash 报告地址 0x1d61cf9 处的字节与真实指令 ===')
print('  字节 @0x1d61cf9:', rd(BASE + 0x1d61cf9, 8).hex(' '))
print('  capstone 从 0x1d61cf9 解：')
for i in md.disasm(rd(BASE + 0x1d61cf9, 0x10), 0x1d61cf9):
    print(f'    {i.address:#x} {i.mnemonic} {i.op_str}')
    break
print('  → crash 报告 = fault 指令地址，不一定是 div 指令起始（可能落在指令中间/REX）')

print('\n=== 2) 从函数头顺序解码，找真实 div/idiv 指令 ===')
for label, start, end in (('GetGameTime', 0x1d616c0, 0x1d61de3),
                          ('CastSpellByID 包装器', 0x6965e0, 0x6968d9)):
    code = rd(BASE + start, end - start)
    real = []
    for ins in md.disasm(code, start):
        if ins.mnemonic in ('div', 'idiv'):
            real.append(ins)
    print(f'  {label}: 真实 div/idiv {len(real)} 处')
    for ins in real[:8]:
        print(f'    {ins.address:#x}  {ins.mnemonic:5s} {ins.op_str}')
    print(f'    （顺序解码覆盖到 {start + len(code):#x}，共 {len(code)}B）')
