# -*- coding: utf-8 -*-
# 快速验证本 boot 的锚点：BASE、调度器签名、死代码区 0x40a 是否在位
import ctypes, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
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
md = Cs(CS_ARCH_X86, CS_MODE_64)
print(f'BASE={BASE:#x}')
for name, rva in [('scheduler', 0x42c36c0), ('luaV_execute', 0x444f968),
                   ('index2adr', 0x42bf270), ('dead_index2adr', 0x40a6b10),
                   ('UnitHealth_C', 0x1fa7b50), ('trap_fn', 0x4424130)]:
    d = rd(BASE + rva, 96)
    ins_list = []
    off = 0
    while off < len(d):
        prev = off; got = False
        for ins in md.disasm(d[off:], rva + off):
            got = True; ins_list.append(f'{ins.mnemonic} {ins.op_str}')
            off = ins.address + ins.size - rva
        if off <= prev or not got:
            off = prev + 1
        if len(ins_list) >= 12:
            break
    print(f'\n[{name}] @ rva {rva:#x}:')
    for s in ins_list:
        print(f'  {s}')
