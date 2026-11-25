# -*- coding: utf-8 -*-
# _exp9_trapbytes.py — 检查 GetGameTime trap 处字节，为预检器的字节级扫描定模式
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
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

# GetGameTime c.f = rva 0x1d616c0；trap 报告地址 rva 0x1d61cf9
start = 0x1d61690
code = rd(BASE + start, 0x120)
print(f'=== 原始字节 @ rva {start:#x} ===')
for i in range(0, len(code), 16):
    rva = start + i
    mark = ' <<< TRAP 0x1d61cf9' if rva <= 0x1d61cf9 < rva + 16 else ''
    print(f'{rva:#010x}  {code[i:i+16].hex(" ")}{mark}')

print(f'\n=== capstone 从 trap 前 8 字节解 ===')
md = Cs(CS_ARCH_X86, CS_MODE_64)
for ins in md.disasm(rd(BASE + 0x1d61cf0, 0x20), 0x1d61cf0):
    print(f'  {ins.address:#x}  {ins.mnemonic:8s} {ins.op_str}')
    if ins.address > 0x1d61d05:
        break

# 全函数字节级 div/idiv 扫描（F6/F7 reg=6,7 + 可选 REX 前缀）
rng = (0x1d616c0, 0x1d61de3)
body = rd(BASE + rng[0], rng[1] - rng[0])
print(f'\n=== 字节级 div/idiv 扫描（F6/F7 且 modrm.reg∈{6,7}）body={len(body)}B ===')
hits = []
for i in range(len(body) - 1):
    b = body[i]
    if b in (0xF6, 0xF7):
        modrm = body[i + 1]
        if (modrm >> 3) & 7 in (6, 7):
            rex = ''
            if i > 0 and 0x40 <= body[i - 1] <= 0x4F:
                rex = f'(REX {body[i-1]:#04x}) '
            hits.append((rng[0] + i, f'{rex}{"div" if (modrm >> 3) & 7 == 6 else "idiv"} modrm={modrm:#04x}'))
for a, d in hits:
    print(f'  {a:#x}  {d}')
print(f'命中 {len(hits)} 处；trap 报告 0x1d61cf9 在列表内: {any(a == 0x1d61cf9 for a, _ in hits)}')
