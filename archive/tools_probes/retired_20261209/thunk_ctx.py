# -*- coding: utf-8 -*-
# thunk_ctx.py — 反汇编活跃槽值函数 + thunk 前后文，判断调用约定（rcx 是否 = L）
# 用法：python thunk_ctx.py <pid>
import ctypes, struct, sys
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
md.detail = False

def disas(rva, n=10, size=64):
    code = rd(BASE + rva, size)
    out = []
    for ins in md.disasm(code, rva):
        out.append(f'{ins.address:#x}: {ins.mnemonic} {ins.op_str}')
        if len(out) >= n:
            break
    return out

print('=== 活跃槽值函数头 ===')
for name, rva in [('0x269d0f0 (slot 5f7f490)', 0x269d0f0),
                   ('0x436cba0 (slot 5f7f4d0)', 0x436cba0),
                   ('0x4340a40 (slot 5fcd548, gc11)', 0x4340a40),
                   ('0x4340ac0 (slot 5fcd550, gc4)', 0x4340ac0),
                   ('0x43409b0 (slot 5fcd568)', 0x43409b0),
                   ('0x3ddbe0 (slot 5fd8460)', 0x3ddbe0),
                   ('0x3dea060 (slot 6425db8, gc2)', 0x3dea060)]:
    print(f'--- {name} ---')
    for line in disas(rva, 8):
        print('  ' + line)

print('\n=== thunk 调用点上下文（thunk 前 32B + thunk 本身）===')
for g in [0x4445164, 0x3ddc31, 0x3e84b01, 0x3ea0dbc, 0x436cf94]:
    print(f'--- thunk {g:#x} ---')
    prev = rd(BASE + g - 32, 32)
    for ins in md.disasm(prev, g - 32):
        print(f'  {ins.address:#x}: {ins.mnemonic} {ins.op_str}')
    print(f'  {g:#x}: (thunk) jmp [slot]')
