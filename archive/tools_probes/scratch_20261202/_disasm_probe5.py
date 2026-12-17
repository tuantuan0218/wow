# -*- coding: utf-8 -*-
# _disasm_probe5.py — 递归下降判定（绕过 clc;jae 花指令尾）+ 混淆率统计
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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86

def reach(start, span=0x400):
    """递归下降：返回 {addr: insn}, 所有 ret 偏移, 间接跳转, 不透明跳转(clc;jae 等)"""
    LIMIT = start + span
    seen, imap, rets, ind, opaque = set(), {}, [], [], []
    stack = [start]
    while stack:
        a = stack.pop()
        while LIMIT > a >= start and a not in seen:
            d = rd(a, 16)
            if not d: break
            g = next(md.disasm(d, a, 1), None)
            if g is None: break
            seen.add(a); imap[a] = g
            m = g.mnemonic
            ops = g.operands
            if m == 'clc':
                pass
            if m in ('call', 'jmp'):
                if ops and ops[0].type == X.X86_OP_IMM:
                    t = ops[0].imm
                    if m == 'jmp':
                        if start <= t < LIMIT: stack.append(t)
                        break
                    if start <= t < LIMIT: stack.append(t)
                else:
                    ind.append((a - start, m, g.op_str))
            elif m.startswith('j') and ops and ops[0].type == X.X86_OP_IMM:
                t = ops[0].imm
                if start <= t < LIMIT: stack.append(t)
            elif m.startswith('ret'):
                rets.append(a - start); break
            elif m in ('int3', 'hlt'):
                break
            elif m == 'ud2':
                break
            a += g.size
    # 不透明跳转：clc 后紧接 jae/jnb/jnc
    for a, g in imap.items():
        if g.mnemonic == 'clc':
            n = a + g.size
            if n in imap and imap[n].mnemonic in ('jae', 'jnb', 'jnc', 'jmp'):
                opaque.append((a - start, n - start, imap[n].mnemonic, imap[n].op_str))
    return imap, rets, ind, opaque

API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))
def rva_of(n):
    v = API.get(n); return None if v is None else int(v, 16)

TARGETS = [('SitStandOrDescendStart', '重点'), ('CastSpellByID', '重点'), ('CastSpell', '重点'),
           ('TargetLastEnemy', '重点'), ('SpellStopCasting', ''), ('issecurevariable', ''),
           ('forceinsecure', ''), ('UnitHealth', '对照'), ('strfind', '对照')]

print('BASE=0x%x' % BASE)
print('\n== 递归下降判定（span=0x400，跳过花指令死字节）==')
print('%-24s %-5s %-11s %-7s %-7s %-6s %s' % ('函数', '标签', 'RVA', '可达条数', 'ret数', '首个ret', '间接跳转/花指令'))
RESULT = {}
for n, tag in TARGETS:
    rva = rva_of(n)
    if rva is None:
        print('%-24s %-5s MISSING' % (n, tag)); RESULT[n] = None; continue
    imap, rets, ind, opaque = reach(BASE + rva)
    first_ret = min(rets) if rets else None
    print('%-24s %-5s 0x%-9x %-9d %-7d %-6s ind=%d opaque=%d'
          % (n, tag, rva, len(imap), len(rets),
             ('+0x%x' % first_ret) if first_ret is not None else 'none', len(ind), len(opaque)))
    RESULT[n] = (rva, imap, rets, ind, opaque)

print('\n== 每个目标：可达 ret 位置 + 花指令跳转细节 ==')
for n, tag in TARGETS:
    r = RESULT.get(n)
    if not r: continue
    rva, imap, rets, ind, opaque = r
    print('\n  [%s] %s  RVA=0x%x' % (tag or '-', n, rva))
    print('    ret 偏移: %s' % ([('+0x%x' % x) for x in sorted(rets)] or 'none(span内无)'))
    if opaque:
        for a, b, m, o in opaque:
            tgt = int(o, 16) - (BASE + rva) if o.startswith('0x') else None
            print('    opaque: +0x%x clc ; +0x%x %s %s  (CF=0 ⇒ 恒跳, 目标偏移 +0x%x)'
                  % (a, b, m, o, tgt if tgt is not None else -1))
    if ind:
        print('    间接跳转: %s' % [('+0x%x %s %s' % x) for x in ind[:8]])
    # 打印 ret 前的返回序列（判断返回值）
    for rr in sorted(rets)[:2]:
        seq = []
        for a in sorted(imap):
            if rr - 0x18 <= a <= rr:
                g = imap[a]
                seq.append('%s %s' % (g.mnemonic, g.op_str))
        print('    ret@+0x%x 前序: %s' % (rr, ' | '.join(seq)))

print('\n== 全表花指令/混淆率（前 64 字节内是否含 clc;jae 或 找不到合法 ret 前就已失步）==')
tot = obf = 0
obf_list = []
for n, v in API.items():
    rva = int(v, 16)
    tot += 1
    bl = rd(BASE + rva, 96)
    # 模式：0xf8 后跟 0x73/0x72 (jae/jb rel8) 或 0xf8 0f 83 (jae rel32)
    hit = False
    for i in range(len(bl) - 2):
        if bl[i] == 0xf8 and bl[i + 1] in (0x73, 0x72):
            hit = True; break
        if bl[i] == 0xf8 and bl[i + 1] == 0x0f and bl[i + 2] in (0x83, 0x82):
            hit = True; break
    if hit:
        obf += 1; obf_list.append((n, rva))
print('  总数 %d  前 96 字节含 clc+条件跳 的可疑混淆: %d (%.1f%%)' % (tot, obf, 100.0 * obf / tot))
for n, r in obf_list[:30]:
    print('    %-42s RVA=0x%x' % (n, r))

print('\n== 0x6965e0 全函数可达 ret（span=0x600）==')
imap, rets, ind, opaque = reach(BASE + 0x6965e0, span=0x600)
print('  可达 %d 条  ret: %s' % (len(imap), [('+0x%x' % x) for x in sorted(rets)]))
print('  函数跨度粗估: +0x%x .. +0x%x' % (min(imap) - (BASE + 0x6965e0), max(imap) - (BASE + 0x6965e0)))
for rr in sorted(rets)[:3]:
    seq = ['%s %s' % (imap[a].mnemonic, imap[a].op_str) for a in sorted(imap) if rr - 0x14 <= a <= rr]
    print('    ret@+0x%x 前序: %s' % (rr, ' | '.join(seq)))
for a, b, m, o in opaque:
    print('  opaque: +0x%x clc ; +0x%x %s %s' % (a, b, m, o))
