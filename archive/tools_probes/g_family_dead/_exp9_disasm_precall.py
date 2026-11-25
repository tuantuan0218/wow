# -*- coding: utf-8 -*-
# _exp9_disasm_precall.py — 零崩溃反汇编：precallC/调度器调 c.f 的调用点 + rdx/r8/r9 语义
# 只读活体 .text（RPM），不 patch 不 call。
import ctypes, struct, sys, json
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
print(f'BASE={BASE:#x}')
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = Cs(CS_ARCH_X86, CS_MODE_64)

# 函数边界
pdata = json.load(open('pdata_funcs.json'))  # [start_rva, end_rva] 列表?
if isinstance(pdata[0], dict):
    starts = [p['start'] if 'start' in p else p.get('rva') for p in pdata]
    ends = [p['end'] if 'end' in p else p.get('end_rva') for p in pdata]
else:
    starts = [p[0] for p in pdata]
    ends = [p[1] for p in pdata]
import bisect
ss = sorted(zip(starts, ends))

def fn_bounds(rva):
    i = bisect.bisect_right([s for s, e in ss], rva) - 1
    if i >= 0:
        s, e = ss[i]
        if s <= rva < e:
            return s, e
    return None

def dis(rva, size, label, stop_at_ret=False):
    va = BASE + rva
    code = rd(va, size)
    print(f'\n===== {label} @ rva {rva:#x} =====')
    n = 0
    for ins in md.disasm(code, va):
        extra = ''
        if '[rip' in ins.op_str:
            tgt = ins.address + ins.size + ins.disp
            extra = f'  ; ->rva {tgt-BASE:#x}'
        print(f'{ins.address - BASE:#x}  {ins.mnemonic:8s} {ins.op_str}{extra}')
        n += 1
        if stop_at_ret and ins.mnemonic == 'ret':
            break
    return n

# 调度器 0x42c36c0：已知 call record {ctx@[rbp+0x140], fn@[rbp+0x148], arg@[rbp+0x150]}，
# call qword [rbp+0x148]。全函数反汇编找 call 前的 rdx/r8/r9 设置。
s, e = fn_bounds(0x42c36c0)
print(f'调度器函数边界: {s:#x}..{e:#x} (大小 {e-s:#x})')
dis(0x42c36c0, min(e - 0x42c36c0, 0x300), '调度器(pcall 包装) 0x42c36c0 起')

# precallC 站点 0x42c32a1 / 0x42c3581 所在函数
for site in (0x42c32a1, 0x42c3581):
    b = fn_bounds(site)
    print(f'\nprecallC 站点 {site:#x} 所在函数: {b}')
