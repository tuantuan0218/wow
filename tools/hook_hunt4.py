# -*- coding: utf-8 -*-
# hook_hunt4.py — 放宽版 luaD_callhook 形态扫描
# 签名：mov REG, qword [BASE+X] (0x58<=X<=0xe8, BASE∈{rcx,rbx,rsi,rdi,r12..r15})
#       后 20 条内同 REG 有 test/cmp 判空 + call REG
# 用法：python hook_hunt4.py <pid> [lo_rva_hex hi_rva_hex]
import ctypes, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
LO = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x4290000
HI = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x44f0000

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, 'OpenProcess fail'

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
print(f'BASE = {BASE:#x}, 扫描区 {LO:#x}..{HI:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

def disasm_all(data, base):
    off = 0
    n = len(data)
    while off < n:
        prev = off
        got = False
        for ins in md.disasm(data[off:], base + off):
            got = True
            yield ins
            off = ins.address + ins.size - base
        if off <= prev or not got:
            off = prev + 1

data = rd(BASE + LO, HI - LO)
ins_list = list(disasm_all(data, LO))
print(f'指令数 {len(ins_list)}')

def parse_mov_ptr(op):
    """'rax, qword ptr [rbx + 0x78]' -> ('rax','rbx',0x78)；失败 None"""
    try:
        dst, mem = op.split(', ', 1)
    except ValueError:
        return None
    if not mem.startswith('qword ptr ['):
        return None
    mem = mem[len('qword ptr ['):-1]  # strip 'qword ptr [' and ']'
    if '+' not in mem:
        return None
    parts = mem.split(' + ')
    if len(parts) != 2:
        return None
    base_reg, off_s = parts[0].strip(), parts[1].strip()
    if off_s.startswith('-'):
        return None
    try:
        X = int(off_s, 16)
    except ValueError:
        return None
    return dst.strip(), base_reg.strip(), X

hits = 0
for i, ins in enumerate(ins_list):
    if ins.mnemonic != 'mov':
        continue
    parsed = parse_mov_ptr(ins.op_str)
    if not parsed:
        continue
    dst, base_reg, X = parsed
    if not (0x58 <= X <= 0xe8):
        continue
    window = ins_list[i + 1:min(i + 21, len(ins_list))]
    has_test = any((k.mnemonic == 'test' and k.op_str == f'{dst}, {dst}') or
                   (k.mnemonic == 'cmp' and k.op_str.startswith(f'{dst}, 0'))
                   for k in window)
    has_call = any(k.mnemonic == 'call' and k.op_str == dst for k in window)
    if has_test and has_call:
        hits += 1
        print(f'\n=== 命中 @rva {ins.address:#x} (基址 {base_reg} + {X:#x}) ===')
        for k in ins_list[max(0, i - 3):min(i + 22, len(ins_list))]:
            print(f'  {k.address:#x}: {k.mnemonic} {k.op_str}')

print(f'\n共 {hits} 个形态命中')
