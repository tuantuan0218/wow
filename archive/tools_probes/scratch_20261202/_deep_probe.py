# -*- coding: utf-8 -*-
# _deep_probe.py — 纯只读深度诊断（仅 ReadProcessMemory，绝不写/分配/启停）
# 任务1: 取 5 个 API 的 closure，解出真身 c.f（穿透 -10003 包装器 upvalue[0]）
# 任务2: 反汇编 CastSpellByID 真身（递归下降 + 花指令剔除）
# 任务3: 反汇编 0x42bf4f0 / 0x42c03b0 判定语义 + 是否触达令牌守卫 0x42c2630
# 任务4: SitStandOrDescendStart 主 action 0x2c83150 的闸门字节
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
assert h, 'OpenProcess 失败（进程已死？）'

# --- 存活确认 ---
k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
code = wt.DWORD(0)
hh = k32.OpenProcess(0x0400, False, PID)
k32.GetExitCodeProcess(hh, ctypes.byref(code))
ALIVE = (code.value == 259)


class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]


mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll


def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0


def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None


def w2(va, off=0):
    d = rd(va + off, 2)
    return struct.unpack('<H', d)[0] if len(d) == 2 else None


def okp(p):
    return 0x100000000 < p < 0x800000000000


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86

JUNK_MN = {'iretd', 'iretdq', 'retf', 'retfq', 'out', 'hlt', 'sti', 'cli', 'ud2', 'in'}


def find_L():
    for rva in (0x828b6f8, 0x65481b0, 0x65481e0):
        cand = q(BASE + rva)
        if not okp(cand):
            continue
        if not okp(q(cand, 0x90)):
            continue
        return cand
    return None


L = find_L()

print('=' * 78)
print('PID=%d  alive=%s exit=%s' % (PID, ALIVE, hex(code.value)))
print('BASE=0x%x  L=0x%x' % (BASE, L or 0))
if L:
    print('L: top=0x%x base=0x%x l_G=0x%x ci=0x%x nCcalls=0x%x gt=0x%x errJmp=0x%x'
          % (q(L, 0x28), q(L, 0x30), q(L, 0x38), q(L, 0x40), q(L, 0x78), q(L, 0x90), q(L, 0xd0)))
print('=' * 78)

# ---------------------------------------------------------------------------
def walk_gt_all(name):
    """照抄 flash_tap.py L117-138 的 key 读取方式"""
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = []
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not okp(kptr):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        nz = nb.split(b'\x00')[0]
        if nz != name:
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        res.append((vptr, q(vptr, 0x30)))
    return res


# ======================= 任务 1 =======================
WRAP = BASE + 0x6965e0
APIS = ['CastSpellByID', 'TargetLastEnemy', 'SitStandOrDescendStart', 'CastSpell', 'SpellStopCasting']
T1 = {}

print('\n' + '#' * 78)
print('# 任务 1：取 closure → 解真身')
print('#' * 78)
for name in APIS:
    print('\n---- %s ----' % name)
    hits = walk_gt_all(name.encode())
    print('  gt 命中副本数: %d' % len(hits))
    if not hits:
        T1[name] = None
        continue
    # 去重
    uniq = []
    seen = set()
    for clo, cf in hits:
        if clo in seen:
            continue
        seen.add(clo); uniq.append((clo, cf))
    print('  去重后 %d 个: %s' % (len(uniq), [hex(c) for c, _ in uniq]))
    recs = []
    for clo, cf in uniq:
        tt10 = b1(clo, 0x10); isC = b1(clo, 0x12); nup = b1(clo, 0x13)
        cf_ = q(clo, 0x30)
        uv0 = q(clo, 0x38); uv0tt = b1(clo, 0x40)
        line = ('    clo=0x%-12x  +0x10tt=%s +0x12isC=%s nup=%s  c.f=0x%x (rva 0x%x)  '
                'upvalue[0]=0x%x tt=%s'
                % (clo, tt10, isC, nup, cf_, cf_ - BASE if cf_ > BASE else 0, uv0, uv0tt))
        print(line)
        real = None
        if uv0tt == 6 and okp(uv0):
            rcf = q(uv0, 0x30)
            real = rcf
            print('         └ upvalue[0] 是闭包 → 真身 c.f=0x%x (rva 0x%x)  </>'
                  % (rcf, rcf - BASE if rcf > BASE else 0))
        elif uv0tt == 8:  # light userdata? 不太可能
            print('         └ upvalue[0] tt=8 (lightuserdata)')
        else:
            print('         └ upvalue[0] tt=%s（非函数）' % uv0tt)
        recs.append(dict(clo=clo, cf=cf_, nup=nup, uv0=uv0, uv0tt=uv0tt, real=real))
    T1[name] = recs

# 汇总
print('\n===== 任务 1 汇总表 =====')
print('%-24s %-14s %-12s %-4s %-4s %-14s' % ('API', 'closure', 'c.f rva', 'nup', 'uv0tt', 'uv0.c.f rva'))
for name in APIS:
    recs = T1.get(name) or []
    if not recs:
        print('%-24s MISSING' % name)
        continue
    for r in recs:
        print('%-24s 0x%-12x 0x%-10x %-4s %-4s %s'
              % (name, r['clo'], r['cf'] - BASE, r['nup'], r['uv0tt'],
                 ('0x%x' % (r['real'] - BASE)) if r['real'] else '-'))


# ======================= 通用反汇编器 =======================
def linear_decode(start, size):
    data = rd(start, size)
    lin = {}
    for g in md.disasm(data, start):
        lin[g.address] = g
    return lin


def build_junk(lin, start, limit):
    """识别花指令块：含 JUNK_MN 的连续区间 + clc 恒跳跳过区 + 互补谓词对"""
    junk_addr = sorted(a for a, g in lin.items() if g.mnemonic in JUNK_MN)
    spans = []
    for a in junk_addr:
        g = lin[a]
        if spans and a - spans[-1][1] <= 0x40:
            spans[-1][1] = max(spans[-1][1], a + g.size)
        else:
            spans.append([a, a + g.size])
    # clc 后紧接 jae/jnb/jnc/jmp：之后到落点的字节全是花
    for a in sorted(lin):
        g = lin[a]
        if g.mnemonic != 'clc':
            continue
        n = a + g.size
        if n in lin and lin[n].mnemonic in ('jae', 'jnb', 'jnc', 'jmp'):
            g2 = lin[n]
            if g2.operands and g2.operands[0].type == X.X86_OP_IMM:
                t = g2.operands[0].imm
                if n + g2.size < t <= limit:
                    spans.append([n + g2.size, t])
    spans.sort()
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])

    def in_junk(a):
        for s, e in merged:
            if s <= a < e:
                return (s, e)
        return None
    return merged, in_junk


def reach(start, span=0x800, tag=''):
    """递归下降，不进 junk 块；返回有序指令列表 + 元信息"""
    limit = start + span
    lin = linear_decode(start, span + 0x40)
    junk, in_junk = build_junk(lin, start, limit)
    seen, order, rets, ind, calls, conds = set(), [], [], [], [], []
    stack = [start]
    while stack:
        a = stack.pop()
        while start <= a < limit and a not in seen:
            if in_junk(a):
                break
            d = rd(a, 16)
            if not d:
                break
            g = next(md.disasm(d, a, 1), None)
            if g is None:
                break
            seen.add(a); order.append(g)
            m = g.mnemonic; ops = g.operands
            if m == 'call':
                if ops and ops[0].type == X.X86_OP_IMM:
                    calls.append((a - start, ops[0].imm))
                    t = ops[0].imm
                    if start <= t < limit:
                        stack.append(t)
                else:
                    calls.append((a - start, None))
                    ind.append((a - start, m, g.op_str))
            elif m == 'jmp':
                if ops and ops[0].type == X.X86_OP_IMM:
                    t = ops[0].imm
                    if start <= t < limit:
                        stack.append(t)
                    break
                ind.append((a - start, m, g.op_str)); break
            elif m.startswith('j') and ops and ops[0].type == X.X86_OP_IMM:
                t = ops[0].imm
                conds.append((a - start, m, g.op_str, t - start if start <= t < limit else None))
                if start <= t < limit:
                    stack.append(t)
            elif m.startswith('ret') or m == 'int3' or m == 'ud2':
                if m.startswith('ret'):
                    rets.append(a - start)
                break
            a += g.size
    order.sort(key=lambda g: g.address)
    return order, rets, ind, calls, conds, junk


def dump(order, start, title, note=None):
    print('\n' + '=' * 78)
    print(title)
    if note:
        print(note)
    print('=' * 78)
    for g in order:
        off = g.address - start
        mk = ''
        m = g.mnemonic
        ops = g.operands
        if m.startswith('ret'):
            mk = '   <== RET'
        elif m == 'call' and ops and ops[0].type == X.X86_OP_IMM:
            t = ops[0].imm
            mk = '   ; call RVA 0x%x' % (t - BASE)
        if m in ('mov', 'cmp', 'movzx') and ops and ops[0].type == X.X86_OP_MEM \
                and ops[0].mem.base == X.X86_REG_RIP:
            ea = g.address + g.size + ops[0].mem.disp
            mk += '   ; [RIP+0x%x] = ABS 0x%x (rva 0x%x)' % (
                ops[0].mem.disp, ea, ea - BASE if ea > BASE else 0)
        print('  +0x%04x  0x%012x  %-14s %s%s' % (off, g.address, m, g.op_str, mk))


# ======================= 任务 2 =======================
print('\n' + '#' * 78)
print('# 任务 2：反汇编 CastSpellByID 真身')
print('#' * 78)
cs_recs = T1.get('CastSpellByID') or []
target_cf = None
for r in cs_recs:
    if r['real']:
        target_cf = r['real']
        break
if target_cf is None:
    print('!! 无法解出真身，任务2 跳过')
else:
    rva = target_cf - BASE
    print('CastSpellByID 真身 c.f = 0x%x (rva 0x%x)' % (target_cf, rva))
    order, rets, ind, calls, conds, junk = reach(target_cf, span=0x2000)
    print('可达指令 %d 条, ret 偏移=%s, 跨度 +0x0..+0x%x'
          % (len(order), [hex(x) for x in sorted(rets)],
             (max(g.address for g in order) - target_cf) if order else 0))
    print('花指令块(junk spans): %s' % [('0x%x-0x%x' % (s - target_cf, e - target_cf)) for s, e in junk])
    dump(order, target_cf, '真身反汇编（递归下降，去 junk，Intel）')

    print('\n--- 重点问答 ---')
    # 1) [L+0xe0] 读
    hl = [g for g in order if g.mnemonic in ('cmp', 'mov', 'movzx', 'test')
          and g.operands and g.operands[0].type == X.X86_OP_MEM
          and not (len(g.operands) > 1 and g.operands[0].mem.base == X.X86_REG_RIP)]
    print('  [Q1] 是否存在 [reg+0xe0] 内存操作（L 全局状态块）:')
    found_e0 = False
    for g in order:
        for o in g.operands:
            if o.type == X.X86_OP_MEM and o.mem.disp == 0xe0:
                print('       +0x%x  %s %s' % (g.address - target_cf, g.mnemonic, g.op_str))
                found_e0 = True
    if not found_e0:
        print('       无 disp==0xe0 的访存')

    # 2) 令牌守卫
    print('  [Q2] 是否 call RVA 0x42c2630 (令牌守卫):',
          any(t == BASE + 0x42c2630 for _, t in calls if t))

    # 3) 所有 call 目标
    print('  [Q3] call 目标清单:')
    for off, t in calls:
        if t is None:
            print('       +0x%x  间接 call' % off)
        else:
            print('       +0x%x  call RVA 0x%x' % (off, t - BASE))

    # 4) 常量/立即数（查 spellID 范围校验、查表）
    print('  [Q4] 立即数/比较:')
    for g in order:
        if g.mnemonic in ('cmp', 'sub', 'add', 'mov') and len(g.operands) >= 2 \
                and g.operands[1].type == X.X86_OP_IMM:
            print('       +0x%x  %s %s' % (g.address - target_cf, g.mnemonic, g.op_str))


# ======================= 任务 3 =======================
print('\n' + '#' * 78)
print('# 任务 3：0x42bf4f0 / 0x42c03b0 语义')
print('#' * 78)
KNOWN3 = {
    0x42c2a10: 'luaD_call', 0x42c2630: '令牌守卫(!)',
    0x42c31c2: 'precallC 变体A', 0x42c34a2: 'precallC 变体B', 0x42c353d: 'precallC 变体C',
    0x42bf270: 'index2adr', 0x6965e0: '通用 -10003 转发器',
    0x42c03b0: 'lua_insert?', 0x42bf4f0: '本目标',
}
for rva in (0x42bf4f0, 0x42c03b0):
    va = BASE + rva
    order, rets, ind, calls, conds, junk = reach(va, span=0x400)
    dump(order, va, 'RVA 0x%x 反汇编' % rva,
         '可达 %d 条 ret=%s junk=%s' % (len(order), [hex(x) for x in sorted(rets)],
                                       [('0x%x-0x%x' % (s - va, e - va)) for s, e in junk]))
    print('  -- call 目标:')
    for off, t in calls:
        if t is None:
            print('     +0x%x  间接' % off)
        else:
            tr = t - BASE
            print('     +0x%x  call RVA 0x%x  %s' % (off, tr, KNOWN3.get(tr, '(未知)')))
    # 递归一层：call 到的本地函数再展开，看是否触达守卫
    print('  -- 一层内联展开（本地 call 目标可达集）:')
    for off, t in calls:
        if t is None or not (BASE <= t < BASE + 0x1000000):
            continue
        o2, r2, i2, c2, cd2, j2 = reach(t, span=0x600)
        sub_calls = sorted(set(cc[1] - BASE for cc in c2 if cc[1]))
        touches = any(cc[1] == BASE + 0x42c2630 for cc in c2)
        print('     call@+0x%x -> RVA 0x%x : %d 条, calls=%s%s'
              % (off, t - BASE, len(o2), ['0x%x' % x for x in sub_calls],
                 '   *** 触达令牌守卫 ***' if touches else ''))


# ======================= 任务 4 =======================
print('\n' + '#' * 78)
print('# 任务 4：SitStandOrDescendStart 主 action 0x2c83150 闸门')
print('#' * 78)
ACT = BASE + 0x2c83150
order, rets, ind, calls, conds, junk = reach(ACT, span=0x400)
dump(order, ACT, '0x2c83150 反汇编（256B 关注区）',
     '可达 %d 条 ret=%s junk=%s' % (len(order), [hex(x) for x in sorted(rets)],
                                   [('0x%x-0x%x' % (s - ACT, e - ACT)) for s, e in junk]))

GATES = []
print('\n  -- rip 相对访存点（闸门候选）:')
for g in order:
    for o in g.operands:
        if o.type == X.X86_OP_MEM and o.mem.base == X.X86_REG_RIP:
            ea = g.address + g.size + o.mem.disp
            sz = {1: 'byte', 2: 'word', 4: 'dword', 8: 'qword'}.get(g.operands[0].size, '?')
            print('     +0x%x  %-8s %-30s  -> ABS 0x%x (rva 0x%x)'
                  % (g.address - ACT, g.mnemonic, g.op_str, ea, ea - BASE if ea > BASE else 0))
            GATES.append((g, ea))
print('\n  -- 条件跳转:')
for off, m, o, tt in conds:
    print('     +0x%x  %-6s %-12s -> %s' % (off, m, o, ('+0x%x' % tt) if tt is not None else 'out'))

# 找 cmp byte [rip+X], 0 后紧跟 jne/jz
print('\n  -- 闸门读写判定:')
for i, g in enumerate(order):
    if g.mnemonic in ('cmp', 'mov', 'test') and g.operands \
            and g.operands[0].type == X.X86_OP_MEM and g.operands[0].mem.base == X.X86_REG_RIP:
        ea = g.address + g.size + g.operands[0].mem.disp
        val = rd(ea, 8)
        print('     +0x%x  %s %s   ABS=0x%x  cur_bytes=%s'
              % (g.address - ACT, g.mnemonic, g.op_str, ea, val.hex()))
        if g.mnemonic == 'cmp' and len(g.operands) > 1 and g.operands[1].type == X.X86_OP_IMM \
                and g.operands[1].imm == 0:
            nxt = order[i + 1] if i + 1 < len(order) else None
            print('        → cmp X,0 后随: %s %s' % (nxt.mnemonic, nxt.op_str) if nxt else '')
            print('        → 闸门字节 @ 0x%x 当前值 = %s' % (ea, val[:1].hex() if val else 'n/a'))
        if g.mnemonic == 'mov' and len(g.operands) > 1 and g.operands[1].type == X.X86_OP_IMM:
            print('        → 写闸门 @ 0x%x  <- %s (当前=0x%s)'
                  % (ea, g.operands[1].imm, val[:1].hex() if val else 'n/a'))

print('\n===== 任务4 结论数据 =====')
for g, ea in GATES:
    v = rd(ea, 1)
    print('  ABS 0x%x (rva 0x%x)  %s %s  当前字节=0x%s'
          % (ea, ea - BASE if ea > BASE else 0, g.mnemonic, g.op_str,
             v.hex() if v else '??'))

print('\nDONE')
