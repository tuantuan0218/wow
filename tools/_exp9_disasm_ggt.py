# -*- coding: utf-8 -*-
# _exp9_disasm_ggt.py — 活体反汇编 GetGameTime c.f (rva 0x1D616C0)，跳转跟随
import ctypes, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = 23852
RVA = 0x1D616C0
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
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
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True
va = BASE + RVA
code = rd(va, 0x400)
# 线性反汇编 + call/jmp 目标跟随（两层）
seen = set()
def dis(start, size, label):
    print(f'\n===== {label} @ {start:#x} (rva {start-BASE:#x}) =====')
    code = rd(start, size)
    for ins in md.disasm(code, start):
        m = ins.mnemonic
        op = ins.op_str
        # 解析 rip 相对
        extra = ''
        if 'rip' in op:
            for o in ins.operands:
                if o.type == 3 and o.mem.base == 41:  # X86_REG_RIP=41? capstone x86 RIP reg id=41
                    pass
        # 简单：计算 rip 相对地址
        if '[rip' in op:
            try:
                disp = ins.disp
                tgt = ins.address + ins.size + disp
                extra = f'  ; -> {tgt:#x} (rva {tgt-BASE:#x})'
            except Exception:
                pass
        if m in ('call', 'jmp') and op.startswith('0x'):
            try:
                tgt = int(op, 16)
                extra = f'  ; -> rva {tgt-BASE:#x}'
            except Exception:
                pass
        print(f'{ins.address:#x}  {m:8s} {op}{extra}')
        if m in ('ret',):
            break
dis(va, 0x400, 'GetGameTime c.f 线性')
