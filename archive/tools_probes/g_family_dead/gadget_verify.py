# -*- coding: utf-8 -*-
# gadget_verify.py — 验证 gadget 0x449e79d 指令形态与冷槽 0x874a708 现值
# 用法：python gadget_verify.py <pid>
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
# gadget 0x449e79d 前后各 0x20
d = rd(BASE + 0x449e77d, 0x50)
off = 0
while off < len(d):
    prev = off; got = False
    for ins in md.disasm(d[off:], 0x449e77d + off):
        got = True
        print(f'{ins.address:#x}: {ins.mnemonic} {ins.op_str}')
        off = ins.address + ins.size - 0x449e77d
    if off <= prev or not got:
        off = prev + 1
    if off > 0x24:
        break
# 槽现值
import struct
sv = rd(BASE + 0x874a708, 8)
print(f'\n槽 0x874a708 现值 = {struct.unpack_from("<Q", sv)[0]:#x}')
# hook 调用链用：验证 callhook 里 call rdi 的 rdi=gadget 会被校验器放行（映像内）——顺带 dump L+0x80..0x90
L = 0x2576dc76208
d2 = rd(L + 0x80, 0x10)
v = struct.unpack_from('<Q', d2, 8)[0]
print(f'L+0x88 (hook) 现值 = {v:#x}')
