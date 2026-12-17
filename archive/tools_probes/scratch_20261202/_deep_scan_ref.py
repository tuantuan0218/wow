# -*- coding: utf-8 -*-
# _deep_scan_ref.py — 线性反汇编扫描区间，找 RIP 相对访存命中目标（只读）
# 用法: python _deep_scan_ref.py <pid> <target_rva_hex> <start_rva> <size> [...]
import ctypes, ctypes.wintypes as wt, struct, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone
PID = int(sys.argv[1]); TGT = int(sys.argv[2], 16)
PAIRS = [(int(sys.argv[i], 16), int(sys.argv[i + 1], 16))
         for i in range(3, len(sys.argv) - 1, 2)]
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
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
TA = BASE + TGT
print('搜索对 RVA 0x%x (ABS 0x%x) 的 RIP 相对访存' % (TGT, TA))
n = 0
for start, size in PAIRS:
    va = BASE + start
    data = rd(va, size)
    # 从每个字节起点尝试解码（覆盖花指令导致的失步），找 RIP-rel 命中
    for i in range(len(data) - 4):
        g = next(md.disasm(data[i:i + 15], va + i, 1), None)
        if g is None:
            continue
        for o in g.operands:
            if o.type == X.X86_OP_MEM and o.mem.base == X.X86_REG_RIP:
                ea = g.address + g.size + o.mem.disp
                if ea == TA:
                    n += 1
                    cur = rd(ea, 8)
                    print('  rva 0x%-9x  %-24s  %-10s %-34s val=%s'
                          % (va + i - BASE, data[i:i + g.size].hex(' '),
                             g.mnemonic, g.op_str, cur.hex()))
print('共 %d 处' % n)
