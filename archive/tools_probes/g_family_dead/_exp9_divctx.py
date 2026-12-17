# -*- coding: utf-8 -*-
# _exp9_divctx.py — 对比 GetGameTime(trap 实证) 与 CastSpellByID(4 次零崩溃) 的 div 上下文
# 目的：找出能区分「校验 trap」与「普通算术除法」的静态特征
import ctypes, struct, sys, re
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

GGT = (0x1d616c0, 0x1d61de3)   # trap 实证（crash 落在 +0x639 的 div）
CSB = (0x6965e0, 0x6968d9)    # CastSpellByID 包装器（4 次零崩溃）
CSB2 = (0x2cb7bf0, 0x2cb82a5) # CastSpellByID 真身

def divs(rng):
    code = rd(BASE + rng[0], rng[1] - rng[0])
    out = []
    for i in range(len(code) - 1):
        if code[i] in (0xF6, 0xF7):
            reg = (code[i + 1] >> 3) & 7
            if reg in (6, 7):
                out.append(rng[0] + i)
    return out

md = Cs(CS_ARCH_X86, CS_MODE_64)
for label, rng in (('GetGameTime (TRAP 实证)', GGT),
                   ('CastSpellByID 包装器 (4次零崩溃)', CSB),
                   ('CastSpellByID 真身 (4次零崩溃)', CSB2)):
    print(f'\n{"="*72}\n{label}  rva [{rng[0]:#x},{rng[1]:#x})\n{"="*72}')
    ds = divs(rng)
    print(f'div/idiv 命中 {len(ds)} 处')
    for d in ds:
        # 取 div 前 4 条指令做上下文（从 -0x20 起解，保证同步）
        start = max(rng[0], d - 0x20)
        code = rd(BASE + start, d - start + 0x10)
        print(f'\n  --- div @ {d:#x} ---')
        prev = []
        for ins in md.disasm(code, start):
            if ins.address > d + 0x04:
                break
            mark = '  <<< DIV' if ins.address == d else ''
            print(f'    {ins.address:#x}  {ins.mnemonic:8s} {ins.op_str}{mark}')
