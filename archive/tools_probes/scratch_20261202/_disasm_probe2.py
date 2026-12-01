# -*- coding: utf-8 -*-
# _disasm_probe2.py — 第二轮只读校验
#  1) 目标 RVA 是否落在可执行区（VirtualQueryEx，只读查询）
#  2) 函数入口前 8 字节是否有 int3/ret/padding 对齐（验证 RVA 真是函数入口）
#  3) 0x6965e0 精确字节 dump + 其 callee 身份（0x41dxxxx / 0x41exxxx 集群）
#  4) api_full_map.json 重复 RVA 统计（映射质量）
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess fail'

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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.syntax = capstone.CS_OPT_SYNTAX_INTEL

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('PartitionId', wt.WORD),
                ('__pad', wt.WORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]

PROT = {0x01: 'NOACCESS', 0x02: 'R', 0x04: 'RW', 0x08: 'WC', 0x10: 'X', 0x20: 'RX', 0x40: 'RWX', 0x80: 'WCX'}
def prot_str(p):
    b = p & 0xff
    s = PROT.get(b, hex(b))
    if p & 0x100: s += '+GUARD'
    if p & 0x200: s += '+NC'
    return s

def vq(va):
    m = MBI()
    r = k32.VirtualQueryEx(h, ctypes.c_void_p(va), ctypes.byref(m), ctypes.sizeof(m))
    return m if r else None

def sec_of(va):
    m = vq(va)
    if not m: return '??'
    return '%s(%s) base=0x%x type=%d' % (prot_str(m.Protect), 'MEM_IMAGE' if m.Type == 0x1000000 else m.Type, m.BaseAddress, m.Type)

API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))
def rva_of(n):
    v = API.get(n); return None if v is None else int(v, 16)

TARGETS = ['SitStandOrDescendStart', 'CastSpellByID', 'CastSpell', 'TargetLastEnemy',
           'SpellStopCasting', 'issecurevariable', 'forceinsecure', 'UnitHealth', 'strfind']

print('BASE=0x%x  SizeOfImage=0x%x' % (BASE, mi.SizeOfImage))
print('\n== 1/2) 目标 RVA 所在内存区段 + 入口前置字节 ==')
for n in TARGETS:
    rva = rva_of(n)
    if rva is None:
        print('  %-24s MISSING' % n); continue
    va = BASE + rva
    pre = rd(va - 8, 8)
    print('  %-24s RVA=0x%-9x %s' % (n, rva, sec_of(va)))
    print('      前置 8 字节: %-24s  入口: %s' % (' '.join('%02x' % b for b in pre),
                                                ' '.join('%02x' % b for b in rd(va, 12))))

print('\n== 3) 0x6965e0 精确 dump ==')
tva = BASE + 0x6965e0
print('  VA=0x%x  %s' % (tva, sec_of(tva)))
raw = rd(tva - 0x20, 0xd0)
for i in range(0, len(raw), 16):
    va = tva - 0x20 + i
    tag = '' 
    if va == tva: tag = '  <== 0x6965e0 起始'
    print('   0x%x  %s%s' % (va, ' '.join('%02x' % b for b in raw[i:i+16]), tag))

print('\n  --- 0x6965e0 起 0x90 字节全反汇编（含填充区）---')
for i in md.disasm(rd(tva, 0x90), tva):
    print('   +0x%03x  %-20s %s' % (i.address - tva, i.mnemonic, i.op_str))

print('\n== 3b) callee 身份识别（截 14 条）==')
CALLEES = [0x41e01c0, 0x41df620, 0x41e11c0, 0x41e03b0, 0x41df4f0, 0x41df0d0,
           0x41e1d70, 0x41e0630, 0x2ba3150, 0x2133dc0, 0x2ba3150]
for c in sorted(set(CALLEES)):
    va = BASE + c
    ins = []
    for i in md.disasm(rd(va, 64), va):
        ins.append('%s %s' % (i.mnemonic, i.op_str))
        if len(ins) >= 14: break
    print('  RVA=0x%-9x %-28s %s' % (c, sec_of(va).split(' ')[0],
                                     ' ; '.join(ins[:6])))
    if ins: print('      ... 共 %d 条首部: %s' % (len(ins), ' | '.join(ins[6:])))
    # 是否含 ret 很快（判断 noreturn/错误函数）
    d = rd(va, 48)
    ins2 = list(md.disasm(d, va))
    r = [i.address - va for i in ins2 if i.mnemonic.startswith('ret')]
    print('      48B 内 ret: %s' % (('+0x%x' % r[0]) if r else 'none'))

print('\n== 4) api_full_map 重复 RVA 统计 ==')
groups = {}
for n, v in API.items():
    rva = int(v, 16)
    groups.setdefault(rva, []).append(n)
dups = {k: v for k, v in groups.items() if len(v) > 1}
print('  总条目 %d  唯一起点 %d  重复起点组 %d  涉及条目 %d'
      % (len(API), len(groups), len(dups), sum(len(v) for v in dups.values())))
for k, v in sorted(dups.items(), key=lambda x: -len(x[1]))[:15]:
    print('   0x%-9x x%d  %s' % (k, len(v), ', '.join(v)))

print('\n== 4b) 全部条目 RVA 是否落在可执行区 ==')
badexec = 0
nonexec = []
for n, v in API.items():
    va = BASE + int(v, 16)
    m = vq(va)
    if not m or not (m.Protect & 0x10 or m.Protect & 0x20 or m.Protect & 0x40 or m.Protect & 0x80):
        nonexec.append((n, int(v, 16)))
print('  非可执行区起点: %d / %d' % (len(nonexec), len(API)))
for n, r in nonexec[:20]:
    print('    %-40s RVA=0x%-9x %s' % (n, r, sec_of(BASE + r)))
