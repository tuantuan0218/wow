# -*- coding: utf-8 -*-
# _layout_probe7.py — 只读终验2：index2adr 分支块、0x68a070 身份、0x42bf0d0 调用者普查
import ctypes, ctypes.wintypes as wt, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h


class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]


mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86


def dis_at(va_abs, n, label):
    data = rd(va_abs, n)
    print(f'\n--- {va_abs:#x} (rva 0x{va_abs - BASE:x}) {label}')
    for i in md.disasm(data, va_abs):
        mk = ''
        if i.mnemonic.startswith('ret'): mk = '   <== RET'
        elif i.mnemonic in ('call', 'jmp') and i.operands and i.operands[0].type == X.X86_OP_IMM:
            mk = f'   -> rva 0x{i.operands[0].imm - BASE:x}'
        print(f'  +0x{i.address - va_abs:03x}  {i.mnemonic:<9} {i.op_str}{mk}')


print('=' * 104)
print('A. index2adr(0x42bf270) 各分支块独立对齐反汇编')
print('=' * 104)
for rva, lbl in ((0x42bf310, 'upvalue 越界 → nilobject'),
                 (0x42bf31f, 'idx == -10000 (LUA_REGISTRYINDEX)'),
                 (0x42bf32e, 'idx == -10001 (LUA_ENVIRONINDEX)'),
                 (0x42bf378, 'idx == -10002 (LUA_GLOBALSINDEX)')):
    dis_at(BASE + rva, 0x40, lbl)

print('\n' + '=' * 104)
print('B. 0x68a070 全长（前 0x180）')
print('=' * 104)
dis_at(BASE + 0x68a070, 0x180, '称 CastSpellByID guard')
print('\n  若 0x6965e0 是 CastSpellByID 包装器，对比 0x68a070 与它:')
print(f'    0x68a070 与 0x6965e0 相距 0x{0x6965e0 - 0x68a070:x}')
dis_at(BASE + 0x6965e0, 0x40, 'flash_tap 所谓的 CastSpellByID 包装 c.f')

print('\n' + '=' * 104)
print('C. 0x42bf0d0 调用者普查（扫 .text 的 e8 rel32），以及 0x42bf0d0 里 0xe0 的语义')
print('=' * 104)
TEX_LO, TEX_HI = 0x1000, 0x42c4000 + 0x400000   # 粗略覆盖 .text，按节读更准
sec = rd(BASE + 0x1000, 0x900000)
callers = []
tgt = 0x42bf0d0
for i in range(len(sec) - 5):
    if sec[i] == 0xE8:
        rel = struct.unpack_from('<i', sec, i + 1)[0]
        if (0x1000 + i + 5 + rel) & 0xffffffffffffffff == tgt:
            callers.append(0x1000 + i)
print(f'  直接 call 0x42bf0d0 的站点 {len(callers)} 个（前 20 个 rva）:')
for c in callers[:20]:
    print(f'    rva 0x{c:x}')
print(f'  …共 {len(callers)}')

print('\n[完成]')
