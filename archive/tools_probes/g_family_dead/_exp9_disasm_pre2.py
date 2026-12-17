# -*- coding: utf-8 -*-
# _exp9_disasm_pre2.py — precallC 函数 A(0x42C32A0)/B 前段(0x42C35C0) 反汇编，重点 c.f 调用点前 rcx/rdx/r8/r9
import ctypes, struct, sys, json, bisect
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 25064
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = Cs(CS_ARCH_X86, CS_MODE_64)

def dis(rva, size, label):
    va = BASE + rva
    code = rd(va, size)
    print(f'\n===== {label} @ rva {rva:#x} ({size:#x}B) =====')
    for ins in md.disasm(code, va):
        extra = ''
        if '[rip' in ins.op_str:
            tgt = ins.address + ins.size + ins.disp
            extra = f'  ; ->rva {tgt-BASE:#x}'
        # 标注间接调用/跳转
        mark = ' ★' if ins.mnemonic in ('call', 'jmp') and ('rdi' in ins.op_str or 'rax' in ins.op_str or 'r10' in ins.op_str or '[rbp' in ins.op_str or '[rsp' in ins.op_str) else ''
        print(f'{ins.address - BASE:#x}  {ins.mnemonic:8s} {ins.op_str}{extra}{mark}')

dis(0x42C32A0, 0x320, '函数A precallC 本体(含站点 0x42c32a1)')
dis(0x42C35C0, 0x100, '函数B 前段(0x42c3581 站点所在，至调度器前)')
