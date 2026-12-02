# -*- coding: utf-8 -*-
# _layout_probe.py — 纯只读内存诊断：判定 ci@L+0x40 / 0xe0 之争，func 在 ci+0 还是 ci+8
# 只用 ReadProcessMemory。禁止 WriteProcessMemory / VirtualAllocEx / CreateRemoteThread。
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
PTR_LO, PTR_HI = 0x100000000, 0x800000000000

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
# 0x0410 = PROCESS_QUERY_INFORMATION | PROCESS_VM_READ —— 只读
h = k32.OpenProcess(0x0410, False, PID)
assert h, f'OpenProcess(READ) fail err={ctypes.get_last_error()}'


class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]


def module_base():
    mods = (ctypes.c_void_p * 8)()
    need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    assert mods[0], 'EnumProcessModulesEx 空——进程已死？'
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll, mi.SizeOfImage


BASE, IMGSZ = module_base()
IMG_END = BASE + IMGSZ


def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else None


def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None


def d4(va, off=0):
    d = rd(va + off, 4)
    return struct.unpack('<I', d)[0] if len(d) == 4 else None


def isptr(v):
    return v is not None and PTR_LO < v < PTR_HI


def in_img(v):
    return v is not None and BASE <= v < BASE + 0x10000000


def find_L():
    for rva in L_ANCHOR_RVAS:
        cand = q(BASE + rva)
        if not isptr(cand):
            continue
        gt = q(cand + 0x90)
        if not isptr(gt):
            continue
        if b1(gt + 0x10) == 5:
            print(f'[+] L 命中 anchor rva={rva:#x}')
            return cand
    return None


def tt_name(t):
    return {0: 'NIL', 3: 'NUMBER', 4: 'STRING', 5: 'TABLE', 6: 'FUNCTION',
            7: 'USERDATA', 8: 'THREAD', 2: 'BOOLEAN', 9: 'LIGHTUSERDATA'}.get(t, f'?{t}')


print(f'BASE = {BASE:#x}   SizeOfImage = {IMGSZ:#x}   IMG_END = {IMG_END:#x}')

L = find_L()
assert L, 'L 未找到（角色可能未进世界）'
print(f'[+] L = {L:#x}\n')

# ============================================================
# 任务 1: dump L+0x00 .. L+0x110
# ============================================================
print('=' * 96)
print('任务 1 — L 结构 dump（0x110 字节，8 字节分组）')
print('=' * 96)
print(f'{"off":>7}  {"value":>18}  {"ptr?":<5}  {"img?":<4}  {"as_TValue(val,tt@+8)":<26} note')
dump = rd(L, 0x110)
assert len(dump) == 0x110, f'L dump 短读 {len(dump)}'
known = {0x28: 'top', 0x30: 'base', 0x38: 'l_G(?)', 0x40: 'ci(宣称)', 0x48: 'savedpc(?)',
         0x50: 'stack_last(?)', 0x58: 'stack(?)', 0x60: 'end_ci(?)', 0x68: 'base_ci(?)',
         0x78: 'nCcalls', 0x88: 'hook', 0x90: 'gt', 0xd0: 'errorJmp', 0xe0: '??(报告称 ci)'}
Lmap = {}
for off in range(0, 0x110, 8):
    v = struct.unpack_from('<Q', dump, off)[0]
    Lmap[off] = v
    p = isptr(v)
    im = in_img(v)
    extra = ''
    if p:
        rt = b1(v + 0x10)
        if rt is not None:
            extra = f'[+0x10]tt={rt}'
    note = known.get(off, '')
    if off == 0x28 or off == 0x30:
        note += f' (栈指针={p})'
    print(f'  0x{off:03x}  {v:#018x}  {"Y" if p else ".":<5}  {"Y" if im else ".":<4}  {extra:<26} {note}')

# ============================================================
# 任务 2: ci / func 判定
# ============================================================
print()
print('=' * 96)
print('任务 2 — 候选检验：每个"像指针"的 P，检验 P 作为 TValue* 与 P 作为 CallInfo 的两种读法')
print('=' * 96)
print(f'{"L_off":>7}  {"P":>18}  {"[P+0]":>18} {"[P+8]":>18} {"tt(P+8)":>10}  {"func@P 假设":<40}')
cands = []
for off in range(0, 0x110, 8):
    P = Lmap[off]
    if not isptr(P):
        continue
    v0 = q(P, 0)
    v8 = q(P, 8)
    tt8 = d4(P, 8)
    refc = rd(P, 0x20)
    if len(refc) < 0x20:
        continue
    # (b) P+0x08 处 4 字节 == 6 ?
    okA = (tt8 == 6)
    # (c) closure = q(P+0); closure+0x30 在映像内？
    clo_a = q(P, 0)
    cf_a = q(clo_a, 0x30) if isptr(clo_a) else None
    okC = in_img(cf_a)
    # (d) P+0x00 8字节作为 pointer（即 P 本身当 CallInfo，q(P+0)=func 指针）→ q(func+8)==6 ?
    pt = v0
    tt_func = d4(pt, 8) if isptr(pt) else None
    okD = (tt_func == 6)
    tagA = 'TValue:tt@+8=%s%s' % (tt8, ' ***FUNC***' if okA else '')
    print(f'  0x{off:03x}  {P:#018x}  {v0:#018x} {v8:#018x} {str(tt8):>10}  {tagA:<40}')
    if okA and okC:
        cands.append(('TValue@P', off, P, okA, okC, okD))
    if okD and in_img(q(pt, 0x30)):
        cands.append(('CallInfo@P(func=q(P+0))', off, P, okA, okC, okD))

print('\n  --- 满足 (tt(P+8)==6 且 q(q(P)+0x30) 在映像内 = C 闭包) 的候选 ---')
hit = 0
for kind, off, P, okA, okC, okD in cands:
    clo = q(P, 0)
    cf = q(clo, 0x30)
    print(f'  L_off=0x{off:03x}  ci候选={P:#x}  func={P:#x}  tt={d4(P,8)}  closure={clo:#x}  '
          f'closure+0x30(c.f)={cf:#x}  rva={cf - BASE:#x}  [{kind}]')
    hit += 1
if not hit:
    print('  （无）')

# ---------- 直接验证现有假设 ----------
print('\n' + '-' * 96)
print('核心：按 flash_tap.py 假设 ci_A = q(L+0x40)，验证 func 在 ci_A+0 还是 ci_A+8')
print('-' * 96)
ci_A = Lmap[0x40]
ci_E = Lmap[0xe0]
print(f'  ci_A = q(L+0x40) = {ci_A:#x}')
print(f'  q(ci_A+0x00) = {q(ci_A, 0) if ci_A else None}')
print(f'  q(ci_A+0x08) = {q(ci_A, 8) if ci_A else None}')
for off in (0, 8):
    tv = q(ci_A, off)
    if tv is None:
        print(f'  func@ci_A+0x{off:x}: 读失败')
        continue
    val = q(tv, 0)
    tt = d4(tv, 8)
    cf = q(val, 0x30) if isptr(val) else None
    print(f'  func@ci_A+0x{off:x} = {tv:#x} → TValue{{ value.gc={val:#x}, tt={tt}({tt_name(tt)}), '
          f'closure+0x30={cf if cf is None else hex(cf)}'
          f'{" rva=0x%x" % (cf - BASE) if in_img(cf) else ""} }}')
    print(f'      -> tt==6 ? {"*** YES ***" if tt == 6 else "no"}')

print(f'\n  ci_B = q(L+0xe0) = {ci_E:#x}')
if isptr(ci_E):
    print(f'  q(ci_B+0x00) = {q(ci_E, 0)}')
    print(f'  q(ci_B+0x08) = {q(ci_E, 8)}')
    for off in (0, 8):
        tv = q(ci_E, off)
        if tv is None:
            continue
        val = q(tv, 0)
        tt = d4(tv, 8)
        print(f'  func@ci_B+0x{off:x} = {tv:#x} → TValue{{ value.gc={val:#x}, tt={tt}({tt_name(tt)}) }}'
              f'  tt==6 ? {"*** YES ***" if tt == 6 else "no"}')
print(f'\n  q(L+0x40) == q(L+0xe0) ? {ci_A == ci_E}    (ci_A={ci_A:#x} ci_E={ci_E:#x})')

# ============================================================
# 任务 3: gt 走查已知闭包
# ============================================================
print()
print('=' * 96)
print('任务 3 — gt 走查 strfind / UnitHealth 闭包')
print('=' * 96)


def walk_gt_all(name):
    gt = q(L, 0x90)
    node = q(gt, 0x28)
    res = []
    if not isptr(node):
        return res
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not isptr(kptr):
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


known_clo = {}
for nm in (b'strfind', b'UnitHealth'):
    got = walk_gt_all(nm)
    known_clo[nm] = got
    print(f'  {nm.decode()}: {len(got)} 个副本')
    for v, cf in got:
        print(f'     closure={v:#x}  cf={cf:#x}  rva={cf - BASE:#x}')

print('\n  --- func TValue.value.gc 与已知 closure 比对 ---')
test_vals = []
if isptr(ci_A):
    for off in (0, 8):
        tv = q(ci_A, off)
        if isptr(tv):
            test_vals.append((f'ci_A+0x{off:x}', q(tv, 0)))
if isptr(ci_E):
    for off in (0, 8):
        tv = q(ci_E, off)
        if isptr(tv):
            test_vals.append((f'ci_B+0x{off:x}', q(tv, 0)))
for where, val in test_vals:
    matched = []
    for nm, lst in known_clo.items():
        for v, cf in lst:
            if v == val:
                matched.append(f'{nm.decode()}({v:#x})')
    print(f'  {where}: value.gc={val:#x} → {"匹配 " + ", ".join(matched) if matched else "不匹配任何已知闭包"}')

# 顺带：当前 ci_A 的 func 指向闭包的类型信息
if isptr(ci_A):
    for off in (0, 8):
        tv = q(ci_A, off)
        if not isptr(tv):
            continue
        val = q(tv, 0)
        if not isptr(val):
            continue
        print(f'\n  [闭包元信息] ci_A+0x{off:x} → value.gc={val:#x}: '
              f'tt@+0x10={b1(val, 0x10)} isC@+0x12={b1(val, 0x12)} nup@+0x13={b1(val, 0x13)} '
              f'cf@+0x30={q(val, 0x30)}')

# 当前 L->ci 链
print('\n  --- L->ci 链表（func/top 打印，最多 6 层）---')
ci = Lmap[0x40]
for k in range(6):
    if not isptr(ci):
        break
    f0 = q(ci, 0)
    f8 = q(ci, 8)
    tt0 = d4(ci, 0)
    tt8 = d4(ci, 8)
    print(f'    ci[{k}]={ci:#x}  [ci+0]={f0:#x}(tt={tt0})  [ci+8]={f8:#x}(tt={tt8})')
    if ci == Lmap.get(0x68):
        break
    nxt = q(ci, 0x20)  # 猜测 prev 链位置；仅探测
    # Lua 5.1 CallInfo: func, top, base, savedpc, ... prev 在末尾；先尝试常见位置
    ci = nxt if isptr(nxt) and nxt < ci else None

# ============================================================
# 任务 4: 反汇编
# ============================================================
print()
print('=' * 96)
print('任务 4 — capstone 反汇编（x86-64 Intel）')
print('=' * 96)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86


def dis(rva, n=64, label=''):
    va = BASE + rva
    data = rd(va, n)
    print(f'\n--- rva 0x{rva:x}  va {va:#x}  ({len(data)}B)  {label} ---')
    if len(data) < n:
        print(f'  [短读 {len(data)}B]')
    cnt = 0
    for i in md.disasm(data, va):
        mark = ''
        if i.mnemonic == 'ret' or i.mnemonic.startswith('ret'):
            mark = '   <== RET'
        elif i.mnemonic == 'call' and i.operands and i.operands[0].type == X.X86_OP_IMM:
            mark = f'   -> rva 0x{i.operands[0].imm - BASE:x}'
        elif i.mnemonic == 'jmp' and i.operands and i.operands[0].type == X.X86_OP_IMM:
            mark = f'   -> rva 0x{i.operands[0].imm - BASE:x}'
        elif i.mnemonic == 'int3':
            mark = '   <== int3'
        print(f'  +0x{i.address - va:03x}  {i.mnemonic:<10} {i.op_str}{mark}')
        cnt += 1
    print(f'  [共 {cnt} 条指令]')
    return data


dis(0x42bf0d0, 64, '报告称 mov rax,[rcx+0xe0]; ret')
dis(0x42c11c0, 64, '调用方称 pushvalue / 报告称 index2adr(伪索引)')
dis(0x68a070, 64, 'CastSpellByID guard 内唯一业务调用')
dis(0x42c01c0, 64, '称 lua_gettop')
dis(0x42bf620, 64, '称 lua_settop / checkstack')
dis(0x42bf270, 96, 'crash 报告称 index2adr（对照）')
dis(0x42c2630, 96, 'precallC 令牌守卫（对照，含 call 0x42bf0d0）')

# ============================================================
# 任务 5: 0x42bf0d0(L) 返回值身份
# ============================================================
print()
print('=' * 96)
print('任务 5 — 0x42bf0d0(L) 返回什么')
print('=' * 96)
v_e0 = q(L, 0xe0)
v_40 = q(L, 0x40)
print(f'  L+0xe0 = {v_e0:#x}')
print(f'  L+0x40 = {v_40:#x}')
if isptr(v_e0):
    print(f'  [L+0xe0] 起 0x40 字节:')
    b = rd(v_e0, 0x40)
    for o in range(0, min(0x40, len(b)), 8):
        x = struct.unpack_from('<Q', b, o)[0]
        print(f'    +0x{o:02x}  {x:#018x}  {"ptr" if isptr(x) else ""}')
# 找 ci_A 在 L 中的位置：扫描 L..L+0x200 看有没有 == ci_A 的槽
print('\n  扫描 L+0x00..L+0x200 中哪些槽 == ci_A(=q(L+0x40)) 或 == func 指针:')
ciA = v_40
funcs = []
if isptr(ciA):
    for off in (0, 8):
        t = q(ciA, off)
        if isptr(t):
            funcs.append(t)
scan = rd(L, 0x200)
if len(scan) == 0x200:
    for o in range(0, 0x200, 8):
        x = struct.unpack_from('<Q', scan, o)[0]
        if x == ciA:
            print(f'    L+0x{o:03x} = {x:#x}  == ci_A')
        for k, fv in enumerate(funcs):
            if x == fv:
                print(f'    L+0x{o:03x} = {x:#x}  == func@ci_A+0x{k*8:x}')

print('\n  >>> 0x42bf0d0(L) 若为 mov rax,[rcx+0xe0];ret，则返回 =', hex(v_e0) if v_e0 else v_e0)
print(f'      == q(L+0x40) (ci_A)      ? {v_e0 == v_40}')
for k, fv in enumerate(funcs):
    print(f'      == func@ci_A+0x{k*8:x}          ? {v_e0 == fv}   ({fv:#x})')
if isptr(v_e0):
    val0 = q(v_e0, 0)
    print(f'      [返回+0] = {val0:#x}  (hook_arm2 报告 cmp [rax],期望令牌 → 期望令牌={val0:#x})')
    print(f'      [返回+0] 是否 == ci_A ? {val0 == v_40}')
print('\n[完成]')
