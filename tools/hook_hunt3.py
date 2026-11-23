# -*- coding: utf-8 -*-
# hook_hunt3.py — luaD_callhook 形态签名扫描（核心区）
# 签名：mov rax,[rcx+X] (0x58<=X<=0xe0) ; test rax,rax ; jz ; ... ; call rax
#      即「从首参结构体加载函数指针、判空后间接调用」——luaD_callhook 的必然形态
# 用法：python hook_hunt3.py <pid>
import ctypes, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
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
print(f'BASE = {BASE:#x}')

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

# 核心区扫描：lua 核心函数带 0x4290000..0x44f0000
LO, HI = 0x4290000, 0x44f0000
data = rd(BASE + LO, HI - LO)
print(f'读取 {len(data):#x} 字节')

ins_list = list(disasm_all(data, LO))
print(f'指令数 {len(ins_list)}')

# 找 mov rax,[rcx+X]（0x58<=X<=0xe0）后 8 条指令内有 test rax,rax 与 call rax 的
hits = 0
for i, ins in enumerate(ins_list):
    if ins.mnemonic != 'mov' or ins.op_str != 'rax, qword ptr [rcx' + ' ':
        continue
    # op_str 形如 'rax, qword ptr [rcx + 0x78]'
    op = ins.op_str
    if not op.startswith('rax, qword ptr [rcx'):
        continue
    try:
        off_s = op.split('+')[-1].rstrip(']').strip()
        X = int(off_s, 16)
    except (ValueError, IndexError):
        continue
    if not (0x58 <= X <= 0xe0):
        continue
    # 后 12 条内找 test rax,rax 与 call rax
    has_test = any(ins_list[j].mnemonic == 'test' and ins_list[j].op_str == 'rax, rax'
                   for j in range(i + 1, min(i + 13, len(ins_list))))
    has_call = any(ins_list[j].mnemonic == 'call' and ins_list[j].op_str == 'rax'
                   for j in range(i + 1, min(i + 13, len(ins_list))))
    if has_test and has_call:
        hits += 1
        print(f'\n=== 命中 @rva {ins.address:#x} (L->hook? +{X:#x}) ===')
        for j in range(max(0, i - 3), min(i + 14, len(ins_list))):
            k = ins_list[j]
            print(f'  {k.address:#x}: {k.mnemonic} {k.op_str}')

print(f'\n共 {hits} 个形态命中')
