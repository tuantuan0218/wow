# -*- coding: utf-8 -*-
# _layout_probe3.py — 只读：CallInfo 实证 + 活帧捕获 + 反汇编 + 0xe0 身份
import ctypes, ctypes.wintypes as wt, struct, sys, time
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
h = k32.OpenProcess(0x0410, False, PID); assert h


class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]


mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE, IMGSZ = mi.lpBaseOfDll, mi.SizeOfImage


def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def q(va, off=0):
    if va is None: return None
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else None


def d4(va, off=0):
    if va is None: return None
    d = rd(va + off, 4)
    return struct.unpack('<I', d)[0] if len(d) == 4 else None


def b1(va, off=0):
    if va is None: return None
    d = rd(va + off, 1)
    return d[0] if d else None


def isptr(v): return v is not None and PTR_LO < v < PTR_HI
def in_img(v): return v is not None and BASE <= v < BASE + 0x10000000


def find_L():
    for rva in L_ANCHOR_RVAS:
        c = q(BASE + rva)
        if isptr(c) and isptr(q(c, 0x90)) and b1(q(c, 0x90), 0x10) == 5:
            return c
    return None


L = find_L(); assert L
gt = q(L, 0x90)
base_ci = q(L, 0x68); end_ci = q(L, 0x60)
print(f'BASE={BASE:#x}  L={L:#x}  gt={gt:#x}  base_ci={base_ci:#x}  end_ci={end_ci:#x}')

# ---------------- gt 已知闭包 ----------------
def walk_gt_all(name):
    node = q(gt, 0x28)
    res = []
    if not isptr(node): return res
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not isptr(kptr): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        if rd(kptr + 0x20, 32).split(b'\x00')[0] != name: continue
        if b1(nk + 8) != 6: continue
        vptr = q(nk, 0)
        res.append((vptr, q(vptr, 0x30)))
    return res


known = {}
for nm in (b'strfind', b'UnitHealth', b'GetTime', b'UnitName'):
    lst = walk_gt_all(nm)
    known[nm] = lst
    print(f'  gt[{nm.decode():11s}] {len(lst)} 副本: ' +
          ', '.join(f'{v:#x}(cf rva 0x{c - BASE:x})' for v, c in lst[:4]) + (' …' if len(lst) > 4 else ''))

clo2name = {}
for nm, lst in known.items():
    for v, c in lst:
        clo2name.setdefault(v, []).append(nm.decode())

# ---------------- 活帧捕获 ----------------
print('\n' + '=' * 104)
print('活帧捕获：紧凑轮询 L+0x28..L+0x70（只读），抓 ci!=base_ci 的快照')
print('=' * 104)
snaps = []
t0 = time.time(); n = 0
while time.time() - t0 < 8.0 and len(snaps) < 12:
    blk = rd(L + 0x28, 0x50)          # top,base,l_G,ci,savedpc,stack_last,stack,end_ci,base_ci,stacksize/size_ci
    if len(blk) < 0x50:
        break
    n += 1
    top_, base_, lG_, ci_, spc_, sl_, st_, eci_, bci_ = struct.unpack_from('<9Q', blk, 0)
    if ci_ != bci_ and isptr(ci_):
        fp = q(ci_, 8)
        if isptr(fp) and b1(fp, 8) == 6:
            snaps.append((ci_, fp, q(fp), top_, base_, q(ci_, 0), q(ci_, 0x10), q(ci_, 0x18)))
print(f'  轮询 {n} 次，捕获到 tt==6 的活跃帧 {len(snaps)} 个')

showed = 0
for (ci_, fp, val, top_, base_, cbase, ctop, spc) in snaps[:6]:
    print(f'\n  --- snapshot ---')
    print(f'  L->top={top_:#x} L->base={base_:#x}')
    print(f'  L->ci ={ci_:#x}')
    print(f'    ci+0x00 = {cbase:#x}   (== L->base ? {cbase == base_})')
    print(f'    ci+0x08 = {fp:#x}   (== L->base-0x18 ? {fp == base_ - 0x18})')
    print(f'    ci+0x10 = {ctop:#x}  (== L->top ? {ctop == top_})')
    print(f'    ci+0x18 = {spc:#x}   (savedpc, 映像内? {in_img(spc)})')
    print(f'  func TValue @ {fp:#x}: value.gc={val:#x}  tt@+8={b1(fp, 8)}  tt@+0x10={d4(fp, 0x10)}')
    cf = q(val, 0x30)
    print(f'    value+0x10={b1(val, 0x10)} isC={b1(val, 0x12)} nup={b1(val, 0x13)}  c.f=value+0x30={cf if cf is None else hex(cf)}'
          f'{"  rva=0x%x" % (cf - BASE) if in_img(cf) else ""}')
    print(f'    匹配 gt 闭包: {clo2name.get(val, "无")}')
    # 反向验证：ci+0 当 func 会怎样
    fp0 = q(ci_, 0)
    print(f'    [反证] 若 func@ci+0 = {fp0:#x} → tt@+8 = {b1(fp0, 8) if isptr(fp0) else "n/a"}')
    showed += 1

# ---------------- 0xe0 身份 ----------------
print('\n' + '=' * 104)
print('q(L+0xe0) 身份分析')
print('=' * 104)
pe = q(L, 0xe0); pa = q(L, 0x40)
print(f'  L          = {L:#x}')
print(f'  q(L+0x40)  = {pa:#x}')
print(f'  q(L+0xe0)  = {pe:#x}      (L - q(L+0xe0) = 0x{L - pe:x})' if isptr(pe) else f'  q(L+0xe0)  = {pe}')
print(f'  q(L+0x38)  = {q(L,0x38):#x}  (l_G)   L_G - L = 0x{q(L,0x38) - L:x}')
print(f'  0x42bf0d0 若为 mov rax,[rcx+0xe0] → 返回 {pe:#x}')
print(f'    == q(L+0x40) (ci)  ? {pe == pa}')
if isptr(pe):
    b = rd(pe, 0x40)
    print(f'  目标对象 {pe:#x} 内容:')
    for o in range(0, len(b), 8):
        v = struct.unpack_from('<Q', b, o)[0]
        note = ''
        if v == L: note = '  <== == L !（回指 lua_State）'
        if v == gt: note = '  <== == gt'
        if v == pa: note = '  <== == ci'
        print(f'    +0x{o:02x}  {v:#018x}{note}')
print(f'\n  L 前后 0x80 字节（找 G/owner 结构边界）:')
b = rd(L - 0x80, 0x100)
for o in range(0, len(b), 8):
    v = struct.unpack_from('<Q', b, o)[0]
    va = L - 0x80 + o
    tag = ''
    if va == L: tag = '  <<< L'
    if va == L + 0x38: tag += '  <<< l_G'
    if va == L + 0x40: tag += '  <<< ci'
    if va == L + 0xe0: tag += '  <<< +0xe0'
    if v == pe: tag += '  (== q(L+0xe0))'
    print(f'    {va:#x}  {v:#018x}{tag}')

# ---------------- 反汇编 ----------------
print('\n' + '=' * 104)
print('反汇编（capstone x86-64 Intel）')
print('=' * 104)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86


def dis(rva, n=64, label=''):
    va = BASE + rva
    data = rd(va, n)
    print(f'\n--- rva 0x{rva:x}  va {va:#x}  {label}')
    print(f'    原始字节: {data.hex()}')
    for i in md.disasm(data, va):
        mark = ''
        if i.mnemonic.startswith('ret'): mark = '   <== RET'
        elif i.mnemonic in ('call', 'jmp') and i.operands and i.operands[0].type == X.X86_OP_IMM:
            mark = f'   -> rva 0x{i.operands[0].imm - BASE:x}'
        elif i.mnemonic == 'int3': mark = '   <== int3'
        print(f'  +0x{i.address - va:03x}  {i.mnemonic:<9} {i.op_str}{mark}')


dis(0x42bf0d0, 32, '① 报告称 mov rax,[rcx+0xe0]; ret')
dis(0x42c11c0, 96, '② 调用方称 pushvalue / 报告称 index2adr')
dis(0x68a070, 96, '③ CastSpellByID guard 内唯一业务调用')
dis(0x42c01c0, 64, '④ 称 lua_gettop')
dis(0x42bf620, 96, '⑤ 称 lua_settop / checkstack')
dis(0x42bf270, 128, '对照：crash 报告称 index2adr')
dis(0x42c2630, 96, '对照：precallC 令牌守卫（内含 call 0x42bf0d0）')

# ---------------- 0x42bf0d0 返回值身份 ----------------
print('\n' + '=' * 104)
print('0x42bf0d0(L) 返回值身份判定')
print('=' * 104)
ret = pe
cand = {
    'q(L+0x40) = L->ci': pa,
    'q(L+0x68) = base_ci': base_ci,
    'q(L+0x60) = end_ci': end_ci,
    'q(L+0x38) = l_G': q(L, 0x38),
    'q(L+0x90) = gt': gt,
}
if isptr(pa):
    cand['q(ci+0x00) = ci->base'] = q(pa, 0)
    cand['q(ci+0x08) = ci->func'] = q(pa, 8)
print(f'  0x42bf0d0(L) 返回 = {ret:#x}')
for k, v in cand.items():
    print(f'    == {k:<26}? {ret == v}   ({v:#x})')
print(f'\n  [返回+0] = {q(ret, 0) if isptr(ret) else "n/a"}')
print(f'  [返回+8] = {q(ret, 8) if isptr(ret) else "n/a"}')
print('\n[完成]')
