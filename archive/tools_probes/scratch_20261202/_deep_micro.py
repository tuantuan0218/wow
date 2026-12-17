# -*- coding: utf-8 -*-
# _deep_micro.py — 全函数逐字节微解码扫描：找 [reg+0xe0]、ci 域比较、E8 call 目标、
# rip-rel 数据引用、立即数比较（只读）
# 用法: python _deep_micro.py <pid> <rva> <size>
import ctypes, ctypes.wintypes as wt, struct, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone
PID = int(sys.argv[1]); RVA = int(sys.argv[2], 16); SIZE = int(sys.argv[3], 16)
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess failed'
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
va = BASE + RVA
data = rd(va, SIZE)
print('微解码扫描 RVA 0x%x..0x%x (%d bytes)' % (RVA, RVA + SIZE, SIZE))

e0hits, cihits, calls, riprefs, immcmp, jtbl = [], [], [], [], [], []
seen_call = set()
for i in range(len(data)):
    g = next(md.disasm(data[i:i + 15], va + i, 1), None)
    if g is None:
        continue
    m, ops = g.mnemonic, g.operands
    # [reg+0xe0]
    for o in ops:
        if o.type == X.X86_OP_MEM and o.mem.base != X.X86_REG_RIP and o.mem.disp == 0xe0:
            e0hits.append((i, g))
    # cmp/test [reg+8]/[reg+0xc] 等（CallInfo/对象域）
    if m in ('cmp', 'test') and len(ops) == 2 and ops[0].type == X.X86_OP_MEM \
            and ops[0].mem.base != X.X86_REG_RIP and ops[0].mem.index == 0 \
            and ops[0].mem.disp in (0x8, 0xc, 0x10, 0x14, 0x18) and ops[0].mem.base != X.X86_REG_RSP:
        cihits.append((i, g))
    # call/jmp rel32
    if m in ('call', 'jmp') and ops and ops[0].type == X.X86_OP_IMM:
        t = ops[0].imm - BASE
        if 0 <= t < 0x9000000:
            k = (i, t)
            if k not in seen_call:
                seen_call.add(k)
                calls.append((i, m, t))
    # rip-rel 数据引用
    for o in ops:
        if o.type == X.X86_OP_MEM and o.mem.base == X.X86_REG_RIP:
            ea = g.address + g.size + o.mem.disp - BASE
            if 0x400000 < ea < 0x9000000:
                riprefs.append((i, m, g.op_str, ea))
    # 立即数比较
    if m in ('cmp',) and len(ops) == 2 and ops[1].type == X.X86_OP_IMM \
            and -0x100 < ops[1].imm < 0x10000 and ops[1].imm not in (0, 1, 2, 4, 8, 0x10, 0x18):
        immcmp.append((i, g))
    # 跳表线索: jmp [reg*8+reg] / mov edx,[rcx+rax*4]
    if m == 'mov' and len(ops) == 2 and ops[1].type == X.X86_OP_MEM \
            and ops[1].mem.index in (X.X86_REG_RAX, X.X86_REG_RCX, X.X86_REG_RDX) \
            and ops[1].mem.scale == 4:
        jtbl.append((i, g))

def show(lst, title, fmt):
    print('\n== %s (%d) ==' % (title, len(lst)))
    for item in lst[:60]:
        print('   ' + fmt(item))

show(e0hits, 'disp==0xe0 访存（L+0xe0 全局状态块候选）',
     lambda t: 'rva 0x%06x  %s %s' % (RVA + t[0], t[1].mnemonic, t[1].op_str))
show(cihits, 'cmp/test [reg+8/0xc/0x10/0x14/0x18]（secure/tainted 域候选）',
     lambda t: 'rva 0x%06x  %s %s' % (RVA + t[0], t[1].mnemonic, t[1].op_str))
show(calls, 'E8/E9 call+jmp rel32 目标',
     lambda t: 'rva 0x%06x  %-4s -> 0x%x' % (RVA + t[0], t[1], t[2]))
show(riprefs, 'rip-rel 数据引用',
     lambda t: 'rva 0x%06x  %s %-30s -> rva 0x%x' % (RVA + t[0], t[1], t[2], t[3]))
show(immcmp, '小立即数 cmp',
     lambda t: 'rva 0x%06x  %s %s' % (RVA + t[0], t[1].mnemonic, t[1].op_str))
show(jtbl, '跳表形态 mov reg,[base+idx*4]',
     lambda t: 'rva 0x%06x  %s %s' % (RVA + t[0], t[1].mnemonic, t[1].op_str))
