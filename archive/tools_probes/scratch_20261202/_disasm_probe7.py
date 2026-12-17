# -*- coding: utf-8 -*-
# _disasm_probe7.py — 最终判定：识别不透明谓词花指令块，还原真实函数体
# 纯只读：OpenProcess(0x0410)+ReadProcessMemory
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))
k32 = ctypes.WinDLL('kernel32', use_last_error=True); psapi = ctypes.WinDLL('psapi', use_last_error=True)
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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86

JUNK_MN = {'iretd', 'iretdq', 'retf', 'retfq', 'out', 'hlt', 'sti', 'cli', 'ud2', 'in',
           'syscall', 'sysenter', 'invlpg', 'lgdt', 'lidt', 'wrmsr', 'rdmsr'}
PAIR = {('jz', 'jnz'), ('je', 'jne'), ('js', 'jns'), ('jc', 'jnc'), ('jb', 'jae'),
        ('jo', 'jno'), ('jp', 'jnp'), ('jl', 'jge'), ('jle', 'jg'), ('jbe', 'ja')}


def analyze(start, span=0x600):
    """线性解码整段，再按不透明谓词剔除 junk 块，返回 (imap_real, rets_real, junk_spans, opaque)"""
    buf = rd(start, span)
    lin = {}
    for g in md.disasm(buf, start):
        lin[g.address] = g
    if not lin:
        return {}, [], [], []

    # 1) 找 junk 块：含 JUNK_MN 的连续区间（相邻指令间隔 < 0x40）
    junk_addr = sorted(a for a, g in lin.items() if g.mnemonic in JUNK_MN)
    spans = []
    END = start + span
    for a in junk_addr:
        if spans and a - spans[-1][1] < 0x60:
            spans[-1][1] = a
        else:
            spans.append([a, a])
    # 扩展 span 到「不透明跳转目标」或 0xcc 填充
    opaque = []
    for sp in spans:
        # 在该块之前 0x40 字节内找 cond jump 指向块之后
        cands = []
        for a, g in lin.items():
            if not (sp[0] - 0x60 <= a <= sp[0] + 0x20):
                continue
            if g.mnemonic.startswith('j') and g.operands and g.operands[0].type == X.X86_OP_IMM:
                t = g.operands[0].imm
                if t > sp[0]:
                    cands.append((a, g.mnemonic, t))
        if cands:
            tgt = min(t for _, _, t in cands)
            names = [m for _, m, t in cands if t == tgt]
            # 判定不透明性
            why = None
            if any(n in ('jae', 'jnb', 'jnc') for n in names):
                # 检查 clc 在前
                for a, g in lin.items():
                    if g.mnemonic == 'clc' and sp[0] - 0x20 <= a <= sp[0]:
                        why = 'clc(CF=0); %s ⇒ 恒跳' % '/'.join(names); break
            if why is None:
                s = set(names)
                for p in PAIR:
                    if p[0] in s and p[1] in s:
                        why = '互补对 %s/%s 同目标 ⇒ 恒跳' % (p[0], p[1]); break
            if why is None:
                why = '前瞻 cond jump(%s) 跨过 junk' % '/'.join(names)
            opaque.append((sp[0] - start, tgt - start, why))
            sp[1] = tgt

    def in_junk(a):
        return any(s <= a < e for s, e in spans)

    # 2) 递归下降，但不进入 junk 块、不在 junk 内落点
    LIMIT = END
    seen, imap, rets, calls = set(), {}, [], []
    stack = [start]
    while stack:
        a = stack.pop()
        while LIMIT > a >= start and a not in seen and not in_junk(a):
            d = rd(a, 16)
            if not d: break
            g = next(md.disasm(d, a, 1), None)
            if g is None: break
            seen.add(a); imap[a] = g
            m, ops = g.mnemonic, g.operands
            if m in ('call', 'jmp') and ops and ops[0].type == X.X86_OP_IMM:
                t = ops[0].imm
                if m == 'call':
                    calls.append((a, t))
                    a += g.size
                    continue
                if start <= t < LIMIT and not in_junk(t):
                    stack.append(t)
                break
            if m.startswith('j') and ops and ops[0].type == X.X86_OP_IMM:
                t = ops[0].imm
                if start <= t < LIMIT and not in_junk(t):
                    stack.append(t)
            elif m.startswith('ret'):
                rets.append(a); break
            elif m in ('int3', 'hlt'):
                break
            a += g.size
    return imap, rets, spans, opaque


API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))
def rva_of(n):
    v = API.get(n); return None if v is None else int(v, 16)

TARGETS = [('SitStandOrDescendStart', '重点'), ('CastSpellByID', '重点'), ('CastSpell', '重点'),
           ('TargetLastEnemy', '重点'), ('SpellStopCasting', ''), ('issecurevariable', ''),
           ('forceinsecure', ''), ('UnitHealth', '对照组'), ('strfind', '对照组')]

print('BASE=0x%x' % BASE)
print('\n=== 剔除花指令块后的真实函数体 ===')
print('%-24s %-4s %-11s %-8s %-6s %-8s %s' % ('函数', '标签', 'RVA', '真实指令', 'ret数', '首个ret', 'junk块'))
STAT = {}
for n, tag in TARGETS:
    rva = rva_of(n)
    if rva is None:
        print('%-24s %-4s MISSING' % (n, tag)); continue
    st = BASE + rva
    imap, rets, spans, opaque = analyze(st)
    fr = (min(rets) - st) if rets else None
    print('%-24s %-4s 0x%-9x %-8d %-6d %-8s %s'
          % (n, tag, rva, len(imap), len(rets), ('+0x%x' % fr) if fr is not None else 'none',
             ','.join('[+0x%x,+0x%x)' % (s - st, e - st) for s, e in spans) or '-'))
    STAT[n] = (rva, imap, rets, spans, opaque)

print('\n=== 不透明谓词细节 ===')
for n, tag in TARGETS:
    if n not in STAT: continue
    rva, imap, rets, spans, opaque = STAT[n]
    print('  [%s] %s' % (tag or '-', n))
    for a, b, why in opaque:
        print('     +0x%x → 恒跳 +0x%x   (%s)' % (a, b, why))
    for rr in sorted(rets)[:2]:
        seq = ['%s %s' % (imap[a].mnemonic, imap[a].op_str) for a in sorted(imap) if rr - 0x14 <= a <= rr]
        print('     ret@+0x%x 前序: %s' % (rr - rva - BASE if False else rr - (BASE + rva), ' | '.join(seq)))

print('\n=== 关键函数真实体完整反汇编（去 junk）===')
for n, span in [('CastSpellByID', 0x380), ('SitStandOrDescendStart', 0x300),
                ('TargetLastEnemy', 0x1c0), ('CastSpell', 0x1a0)]:
    rva = rva_of(n); st = BASE + rva
    imap, rets, spans, opaque = analyze(st, span)
    print('\n--- %s  RVA=0x%x  真实 %d 条  ret=%s ---'
          % (n, rva, len(imap), [hex(r - st) for r in sorted(rets)]))
    for a in sorted(imap):
        g = imap[a]
        tag = ''
        if g.mnemonic.startswith('ret'): tag = '   <== RET'
        elif g.mnemonic == 'call' and g.operands and g.operands[0].type == X.X86_OP_IMM:
            tag = '   ; ->RVA 0x%x' % (g.operands[0].imm - BASE)
        elif g.mnemonic.startswith('j') and g.operands and g.operands[0].type == X.X86_OP_IMM:
            tag = '   ; ->+0x%x' % (g.operands[0].imm - st)
        print('  +0x%03x  %-20s %s%s' % (a - st, g.mnemonic, g.op_str, tag))

print('\n=== 全表 stub 统计（改进判定：真实可达 ret 距入口 <= 0x20 且真实指令数 <= 8）===')
tot = real_stub = early_ret = unread = 0
stublist = []
for n, v in API.items():
    rva = int(v, 16); st = BASE + rva
    tot += 1
    imap, rets, spans, opaque = analyze(st, 0x200)
    if not imap:
        unread += 1; continue
    if not rets:
        continue
    fr = min(rets) - st
    if fr <= 0x20:
        early_ret += 1
    if fr <= 0x20 and len(imap) <= 8:
        real_stub += 1
        stublist.append((n, rva, fr, len(imap)))
print('  总数 %d  读取失败 %d' % (tot, unread))
print('  入口 0x20 内即 ret: %d (%.1f%%)' % (early_ret, 100.0 * early_ret / tot))
print('  真·空壳(ret<=0x20 且真实指令<=8): %d (%.2f%%)' % (real_stub, 100.0 * real_stub / tot))
for n, r, fr, c in stublist:
    print('    %-44s RVA=0x%-9x ret@+0x%x  指令数=%d' % (n, r, fr, c))
