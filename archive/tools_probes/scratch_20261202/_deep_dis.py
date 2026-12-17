# -*- coding: utf-8 -*-
# _deep_dis.py — 花指令感知的递归下降反汇编器（只读）
# 规则（本库实证）：
#   R1 clc; jae/jnb/jnc/jmp T   → 恒跳 T，中间字节 jog
#   R2 test/xor-self/or-self → OF=0,CF=0 → jno/jnc/jae/jnb 恒跳
#   R3 互补对 (jge/jl, jae/jb, je/jne, ja/jbe ...) 同目标 → 恒跳；中间为 junk
#   R4 iretd/retf/out/hlt/sti/cli/ud2 所在区域 → junk
import capstone
X = capstone.x86
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL

NOFLAG = {'mov', 'movzx', 'movsx', 'movsxd', 'lea', 'push', 'pop', 'nop', 'xchg',
          'cqo', 'cdq', 'cwd', 'cbw', 'endbr64', 'prefetch', 'bt', 'bts', 'prefetcht0'}
FLAGSET = {'test', 'cmp', 'add', 'sub', 'xor', 'or', 'and', 'inc', 'dec', 'neg',
           'shl', 'shr', 'sar', 'imul', 'mul', 'div', 'idiv', 'bt', 'rdtsc', 'popcnt',
           'adc', 'sbb', 'not'}
TERM = {'ret', 'jmp', 'ud2', 'int3', 'hlt', 'iretd', 'iretdq', 'retf', 'retfq'}
COMPL = [({'jge'}, {'jl'}), ({'jae', 'jnb', 'jnc'}, {'jb', 'jnae', 'jc'}),
         ({'je', 'jz'}, {'jne', 'jnz'}), ({'ja', 'jnbe'}, {'jbe', 'jna'}),
         ({'jg', 'jnle'}, {'jle', 'jng'}), ({'jo'}, {'jno'}), ({'js'}, {'jns'}),
         ({'jp', 'jpe'}, {'jnp', 'jpo'})]


def compl(a, b):
    for s1, s2 in COMPL:
        if a in s1 and b in s2:
            return True
        if a in s2 and b in s1:
            return True
    return False


class Dis:
    def __init__(self, rd, base):
        self.rd = rd; self.base = base
        self.cache = {}

    def at(self, va):
        if va in self.cache:
            return self.cache[va]
        d = self.rd(va, 16)
        g = next(md.disasm(d, va, 1), None) if d else None
        self.cache[va] = g
        return g

    # ---- 标志位静态判定 ----
    def flagsrc(self, order_by_addr, va, steps=8):
        """往前找最近一条写标志的指令（跳过 NOFLAG），返回 (insn, addr)"""
        keys = [a for a in order_by_addr if a < va]
        keys.sort(reverse=True)
        n = 0
        for a in keys:
            g = order_by_addr[a]
            if g.mnemonic + g.op_str == '':  # 占位
                pass
            if g.mnemonic in NOFLAG:
                continue
            if g.mnemonic in FLAGSET:
                return g
            n += 1
            if n > steps:
                return None
        return None

    def always_taken(self, g, fsrc):
        """返回 True 表示该条件跳转恒成立"""
        m = g.mnemonic
        if fsrc is None:
            return False
        fm = fsrc.mnemonic; ops = fsrc.operands
        of0 = cf0 = False
        zf1 = False
        if fm == 'test':
            of0 = cf0 = True
        elif fm in ('xor', 'sub') and len(ops) == 2 and ops[0].type == X.X86_OP_REG \
                and ops[1].type == X.X86_OP_REG \
                and ops[0].reg == ops[1].reg:
            of0 = cf0 = True; zf1 = True
        elif fm in ('or', 'and') and len(ops) == 2 and ops[0].type == X.X86_OP_REG \
                and ops[1].type == X.X86_OP_REG and ops[0].reg == ops[1].reg:
            of0 = cf0 = True
            if fm == 'and':
                pass
        elif fm == 'cmp' and len(ops) == 2 and ops[0].type == X.X86_OP_REG \
                and ops[1].type == X.X86_OP_REG and ops[0].reg == ops[1].reg:
            of0 = cf0 = True; zf1 = True
        elif fm == 'xor' and len(ops) == 2:
            of0 = cf0 = True
        if of0 and m in ('jno',):
            return True
        if cf0 and m in ('jnc', 'jae', 'jnb', 'jnc'):
            return True
        if zf1 and m in ('je', 'jz'):
            return True
        if cf0 and zf1 and m in ('ja', 'jnbe'):
            return True
        if cf0 and not zf1 and m in ('jbe', 'jna'):
            return True
        return False

    def reach(self, start, end, calls_out=None, maxins=20000):
        """在 [start,end) 内递归下降，跳过已识别的 junk 区间。"""
        self.junk = []           # [(s,e,why)]
        self.order = {}          # addr -> insn
        self.rets = []
        self.ind = []
        self.calls = []
        self.conds = []
        for _round in range(12):     # 多轮：互补对会在后续轮被识别并扩大 junk
            changed = self._pass(start, end, maxins)
            if not changed:
                break
        for _round in range(12):
            changed = self._pass(start, end, maxins)
            if not changed:
                break
        self._detect_compl_pairs(start, end)
        self.junk.sort()
        merg = []
        for s, e, w in self.junk:
            if merg and s <= merg[-1][1]:
                merg[-1][1] = max(merg[-1][1], e)
                merg[-1][2] += ' + ' + w
            else:
                merg.append([s, e, w])
        self.junk = [tuple(x) for x in merg]
        self.order = {a: g for a, g in self.order.items() if not self.in_junk(a)}
        return self.order, self.rets, self.ind, self.calls, self.conds, self.junk

    def in_junk(self, a):
        for s, e, _w in self.junk:
            if s <= a < e:
                return True
        return False
    def _pass(self, start, end, maxins):
        before = len(self.junk)
        seen = {}
        stack = [start]
        rets, ind, calls, conds = [], [], [], []
        while stack:
            a = stack.pop()
            while start <= a < end and a not in seen and not self.in_junk(a):
                g = self.at(a)
                if g is None:
                    break
                seen[a] = g
                m = g.mnemonic; ops = g.operands
                if m in ('iretd', 'iretdq', 'retf', 'retfq', 'ud2', 'out', 'hlt'):
                    self.junk.append((a, a + g.size, 'JUNK_MN:' + m))
                    break
                if m == 'call':
                    if ops and ops[0].type == X.X86_OP_IMM:
                        calls.append((a, ops[0].imm))
                        t = ops[0].imm
                        if start <= t < end:
                            stack.append(t)
                    else:
                        ind.append((a, m, g.op_str))
                    a += g.size; continue
                if m == 'jmp':
                    if ops and ops[0].type == X.X86_OP_IMM:
                        t = ops[0].imm
                        if start <= t < end:
                            stack.append(t)
                    else:
                        ind.append((a, m, g.op_str))
                    break
                if m.startswith('j') and ops and ops[0].type == X.X86_OP_IMM:
                    t = ops[0].imm
                    conds.append((a, m, g.op_str, t))
                    fsrc = self.flagsrc(seen, a)
                    if self.always_taken(g, fsrc):
                        ft = a + g.size
                        if start <= t < end and ft < t and not self.in_junk(ft):
                            self.junk.append((ft, t, '%s 恒跳(%s)' % (m, fsrc.mnemonic)))
                            self.order.clear(); self.rets.clear()
                        if start <= t < end:
                            stack.append(t)
                        break
                    if start <= t < end:
                        stack.append(t)
                    a += g.size; continue
                if m.startswith('ret'):
                    rets.append(a); break
                a += g.size
        self.order.update(seen)
        self.rets = rets; self.ind = ind; self.calls = calls; self.conds = conds
        return len(self.junk) != before

    def _detect_compl_pairs(self, start, end):
        """互补对：两个条件跳同目标且互补，中间是 junk。
        区间 = [fallthrough(a1), T)，两条路径都汇到 T，中间整段不可执行。"""
        cs = sorted(self.conds)
        for i in range(len(cs)):
            a1, m1, o1, t1 = cs[i]
            if not (start <= t1 < end) or t1 <= a1 or self.in_junk(a1):
                continue
            ft = a1 + self.at(a1).size
            if self.in_junk(ft):
                continue
            p, found = ft, None
            while p < t1:
                g = self.at(p)
                if g is None:
                    break
                if g.mnemonic.startswith('j') and g.operands \
                        and g.operands[0].type == X.X86_OP_IMM \
                        and g.operands[0].imm == t1 and compl(m1, g.mnemonic):
                    found = (p, g.mnemonic)
                    break
                if g.mnemonic in ('ret', 'jmp', 'ud2', 'int3'):
                    break
                p += g.size
            if found:
                self.junk.append((ft, t1,
                                  '互补对 %s(0x%x)/%s(0x%x) 均→0x%x'
                                  % (m1, a1, found[1], found[0], t1)))
