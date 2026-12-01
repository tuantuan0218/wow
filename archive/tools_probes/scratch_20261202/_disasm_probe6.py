# -*- coding: utf-8 -*-
# _disasm_probe6.py — 打印完整函数体（递归下降，绝对地址比较修正）
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))
k32 = ctypes.WinDLL('kernel32', use_last_error=True); psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h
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

def reach(start, span=0x400):
    LIMIT = start + span; seen, imap, rets, calls = set(), {}, [], []
    stack = [start]
    while stack:
        a = stack.pop()
        while LIMIT > a >= start and a not in seen:
            d = rd(a, 16)
            if not d: break
            g = next(md.disasm(d, a, 1), None)
            if g is None: break
            seen.add(a); imap[a] = g
            m, ops = g.mnemonic, g.operands
            if m in ('call', 'jmp') and ops and ops[0].type == X.X86_OP_IMM:
                t = ops[0].imm
                if m == 'call': calls.append((a, t))
                if start <= t < LIMIT:
                    stack.append(t)
                    if m == 'jmp': break
                elif m == 'jmp': break
            elif m.startswith('j') and ops and ops[0].type == X.X86_OP_IMM:
                if start <= ops[0].imm < LIMIT: stack.append(ops[0].imm)
            elif m.startswith('ret') or m in ('int3', 'hlt', 'ud2'):
                if m.startswith('ret'): rets.append(a)
                break
            a += g.size
    return imap, rets, calls

def dump(name, rva, span=0x400):
    st = BASE + rva
    imap, rets, calls = reach(st, span)
    print('\n' + '=' * 100)
    print('%s  RVA=0x%x  VA=0x%x  可达 %d 条  跨度 +0x0..+0x%x  ret=%s'
          % (name, rva, st, len(imap), max(imap) - st, [hex(x - st) for x in sorted(rets)]))
    print('=' * 100)
    for a in sorted(imap):
        g = imap[a]
        tag = ''
        if g.mnemonic.startswith('ret'):
            tag = '   <== RET'
        elif g.mnemonic == 'call' and g.operands and g.operands[0].type == X.X86_OP_IMM:
            tag = '   ; ->RVA 0x%x' % (g.operands[0].imm - BASE)
        elif g.mnemonic.startswith('j') and g.operands and g.operands[0].type == X.X86_OP_IMM:
            tag = '   ; ->+0x%x' % (g.operands[0].imm - st)
        print('  +0x%03x  %-22s %s%s' % (a - st, g.mnemonic, g.op_str, tag))
    # ret 前 6 条（返回值可见）
    for rr in sorted(rets):
        seq = ['%s %s' % (imap[a].mnemonic, imap[a].op_str) for a in sorted(imap) if rr - 0x18 <= a <= rr]
        print('  ### ret@+0x%x 前序: %s' % (rr - st, ' | '.join(seq)))

API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))
def rva_of(n):
    v = API.get(n); return None if v is None else int(v, 16)

dump('CastSpellByID / 共享 secure thunk', 0x6965e0, span=0x340)
for n, sp in [('SitStandOrDescendStart', 0x200), ('CastSpell', 0x180), ('TargetLastEnemy', 0x160)]:
    r = rva_of(n); dump(n, r, span=sp)
