# -*- coding: utf-8 -*-
# _deep_dump.py — 用 _deep_dis 打印任意 rva 函数（只读）+ 守卫可达性追踪
# 用法:  python _deep_dump.py <pid> <rva[:size]> ...
#        python _deep_dump.py <pid> --guard <rva> ...     # 递归追 call 图, 找是否触达 0x42c2630
import ctypes, ctypes.wintypes as wt, struct, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _deep_dis import Dis, X

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
ARGS = sys.argv[2:]
GUARD = '--guard' in ARGS
ARGS = [a for a in ARGS if a != '--guard']

k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h


class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]


mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi),
                                      ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll


def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


_pd = rd(BASE + 0x87a1000, 0x284db4)
PD = []
for i in range(len(_pd) // 12):
    b, e, _ = struct.unpack_from('<III', _pd, i * 12)
    if e > b:
        PD.append((b, e))
PD.sort()


def fn_bounds(rva):
    for b, e in PD:
        if b <= rva < e:
            return b, e
    return rva, rva + 0x400


KNOWN = {
    0x42c2a10: 'luaD_call', 0x42c2630: '★令牌守卫★',
    0x42c31c2: 'precallC-A', 0x42c34a2: 'precallC-B', 0x42c353d: 'precallC-C',
    0x42bf270: 'index2adr', 0x6965e0: '通用-10003包装器', 0x42c03b0: 'lua_insert?',
    0x42bf4f0: 'f_call(docall目标)', 0x42c0630: 'f_checkstack?',
    0x42bf130: 'luaD_precall?', 0x4424130: '?retaddr-arg',
    0x2c83150: 'SitStand action', 0x2cb7bf0: 'CastSpellByID 真身',
    0x1d75840: 'TargetLastEnemy 真身', 0x1a89c90: 'SitStandOrDescendStart 真身',
    0x2cb1d00: 'CastSpell 真身', 0x275ef80: 'SpellStopCasting 真身',
    0x4424130: '?',
}
D = Dis(rd, BASE)


def parse(a):
    if ':' in a:
        r, s = a.split(':')
        return int(r, 16), int(s, 16)
    r = int(a, 16)
    return r, None


def disasm_one(rva, size=None, quiet=False):
    if size:
        b, va = rva, BASE + rva
        e = va + size
    else:
        b, e2 = fn_bounds(rva)
        va = BASE + rva
        e = BASE + e2
    ordr, rets, ind, calls, conds, junk = D.reach(va, e)
    if quiet:
        return ordr, rets, ind, calls, conds, junk, va
    print('\n' + '=' * 84)
    print('RVA 0x%x  VA 0x%x  span 0x%x  [.pdata %#x..%#x]'
          % (rva, va, e - va, b, fn_bounds(rva)[1]))
    print('  可达 %d 条  ret=%s' % (len(ordr), [hex(x - va) for x in sorted(rets)]))
    print('=' * 84)
    jd = {}
    for s, ee, w in junk:
        for x in range(s, ee):
            jd[x] = (s, ee, w)
    prev = None
    for a in sorted(ordr):
        # 打印中间的花指令块
        if prev is not None and a > prev:
            spans = sorted({(s, ee, w) for s, ee, w in junk if prev <= s < a})
            for s, ee, w in spans:
                print('  +0x%04x  [JUNK %d bytes] %s' % (s - va, ee - s, w))
        g = ordr[a]; off = a - va
        m, ops = g.mnemonic, g.operands
        mk = ''
        if m.startswith('ret'):
            mk = '   <== RET'
        elif m == 'call' and ops and ops[0].type == X.X86_OP_IMM:
            t = ops[0].imm - BASE
            mk = '   ; ->RVA 0x%x  %s' % (t, KNOWN.get(t, ''))
        elif m.startswith('j') and ops and ops[0].type == X.X86_OP_IMM:
            t = ops[0].imm - BASE
            mk = '   ; ->RVA 0x%x' % t
        for o in ops:
            if o.type == X.X86_OP_MEM and o.mem.base == X.X86_REG_RIP:
                ea = a + g.size + o.mem.disp
                mk += '   ; [RIP%+d] ABS 0x%x rva %s'
                rv = ea - BASE
                cur = rd(ea, 8)
                mk = mk % (o.mem.disp, ea, ('0x%x val=%s' % (rv, cur.hex())))
        print('  +0x%04x  %-13s %s%s' % (off, m, g.op_str, mk))
        prev = a + g.size
    print('  -- calls:')
    for a, t in sorted(calls):
        print('     0x%06x  call 0x%-8x %s' % (a - va, t - BASE, KNOWN.get(t - BASE, '(?)')))
    print('  -- junk:')
    for s, ee, w in junk:
        print('     0x%04x..0x%04x (%d B)  %s' % (s - va, ee - va, ee - s, w))
    if ind:
        print('  -- 间接:', [('0x%x %s %s' % (a - va, m, o)) for a, m, o in ind])
    return ordr, rets, ind, calls, conds, junk, va


if GUARD:
    G = BASE + 0x42c2630
    seenr = {}


    def walk(rva, depth, path):
        if rva in seenr:
            return seenr[rva]
        b, e2 = fn_bounds(rva)
        va, e = BASE + rva, BASE + e2
        if e - va > 0x3000:
            e = va + 0x3000
        ordr, rets, ind, calls, conds, junk = D.reach(va, e)
        seenr[rva] = (ordr, calls)
        return ordr, calls


    def search(rva, depth=0, maxdepth=4, path=None):
        path = path or []
        if depth > maxdepth:
            return None
        ordr, calls = walk(rva, depth, path)
        tgts = sorted(set(t - BASE for _, t in calls if t))
        if 0x42c2630 in tgts:
            return path + [(rva, 'DIRECT->0x42c2630')]
        for t in tgts:
            if t < 0x400000 or t > 0x900000:
                continue
            r = search(t, depth + 1, maxdepth, path + [rva])
            if r:
                return r + [('via', '0x%x' % t)]
        return None


    for rva in [parse(a)[0] for a in ARGS]:
        r = search(rva)
        print('\n[GUARD] 0x%x -> %s' % (rva, ('触达: ' + ' -> '.join(str(x) for x in r)) if r
                                        else '未触达 0x42c2630 (depth<=4)'))
else:
    for a in ARGS:
        rva, sz = parse(a)
        disasm_one(rva, sz)
