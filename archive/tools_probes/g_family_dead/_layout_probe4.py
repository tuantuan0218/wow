# -*- coding: utf-8 -*-
# _layout_probe4.py — 只读收尾：CallInfo previous 链全程验证 func@ci+8、gt 闭包活体命中、L+0xe0 身份
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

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
BASE = mi.lpBaseOfDll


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
gt = q(L, 0x90); G = q(L, 0x38)
base_ci = q(L, 0x68); end_ci = q(L, 0x60); size_ci = d4(L, 0x74)
print(f'BASE={BASE:#x} L={L:#x} G={G:#x}')
print(f'base_ci={base_ci:#x} end_ci={end_ci:#x} size_ci={size_ci}')
print(f'(end_ci-base_ci)/size_ci = {(end_ci - base_ci) / size_ci:.3f}  → sizeof(CallInfo)=0x{(end_ci-base_ci)//(size_ci-1):x} (Lua5.1: end_ci=base_ci+size_ci-1)')

# ---------- 1. G->rootgc 枚举所有 lua_State ----------
print('\n' + '=' * 100)
print('1. G->rootgc 枚举：所有 tt==8(THREAD) 的 lua_State，检查各自的 +0xe0')
print('=' * 100)
for goff in (0, 8, 0x10, 0x18):
    rg = q(G, goff)
    if not isptr(rg):
        continue
    threads = []
    obj = rg; seen = 0
    while isptr(obj) and seen < 400000:
        t = b1(obj, 8)
        if t == 8:
            threads.append(obj)
        obj = q(obj, 0)
        seen += 1
    if len(threads) > 3:
        print(f'  rootgc @G+0x{goff:x} = {rg:#x} 遍历 {seen} 对象，THREAD {len(threads)} 个')
        for t in threads[:12]:
            e0 = q(t, 0xe0)
            print(f'    L={t:#x}  [L+0x40](ci)={q(t,0x40):#x}  [L+0xe0]={e0:#x}'
                  f'  {"  == L-0x38 ✓" if e0 == t - 0x38 else ""}'
                  f'  {"  == 本 L" if t == L else ""}')
        break

# ---------- 2. ci previous 链全程 func@+8 验证 ----------
print('\n' + '=' * 100)
print('2. CallInfo previous(@+0x30) 链：逐帧读 base@0 / func@8 / top@0x10 / savedpc@0x18 / nres+status@0x20')
print('=' * 100)


def chain_report(tag):
    c0 = q(L, 0x40)
    print(f'  [{tag}] L->ci={c0:#x}')
    c = c0; k = 0
    while isptr(c) and k < 8:
        base = q(c, 0); func = q(c, 8); top = q(c, 0x10); spc = q(c, 0x18)
        ns = d4(c, 0x20)
        ok8 = ok0 = None
        if isptr(func):
            ok8 = b1(func, 8)
        if isptr(base):
            ok0 = b1(base, 8)
        v8 = q(func, 0) if isptr(func) else None
        cf = q(v8, 0x30) if isptr(v8) else None
        print(f'    ci[{k}]={c:#x} base={base:#x} func={func:#x} top={top:#x} '
              f'tt(func+8)={ok8}{"  <== FUNCTION ✓" if ok8 == 6 else ""}  '
              f'func.value={v8 if v8 is None else hex(v8)}'
              f'{"  c.f rva=0x%x" % (cf-BASE) if in_img(cf) else ""}  [tt(base+8)={ok0}]')
        if ok8 != 6 and isptr(func):
            print(f'        （非6：value.gc={v8 if v8 is None else hex(v8)}, GC类型@+0x10={b1(v8,0x10)}, '
                  f'isC@+0x12={b1(v8,0x12)}）')
        nx = q(c, 0x30)
        if nx == c or not isptr(nx):
            break
        c = nx; k += 1
    print(f'    → 走到 base_ci? {c == base_ci}（终点 {c:#x}）')


now = q(L, 0x40)
if now != base_ci:
    chain_report('活跃帧')
else:
    print('  当前空闲（ci==base_ci），先抓活跃帧…')

# ---------- 3. 活体抓 strfind / 已知闭包 ----------
print('\n' + '=' * 100)
print('3. 活体轮询：func TValue 是否命中 gt 里的已知闭包（strfind / UnitHealth / GetTime）')
print('=' * 100)


def walk_gt_all(name):
    node = q(gt, 0x28); res = []
    if not isptr(node): return res
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not isptr(kptr): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        if rd(kptr + 0x20, 32).split(b'\x00')[0] != name: continue
        if b1(nk + 8) != 6: continue
        v = q(nk, 0)
        res.append((v, q(v, 0x30)))
    return res


known = {}
for nm in (b'strfind', b'UnitHealth', b'GetTime', b'tostring', b'format', b'find', b'match'):
    for v, cf in walk_gt_all(nm):
        known.setdefault(v, (nm.decode(), cf))
print(f'  已知闭包 {len(known)} 个:')
for v, (nm, cf) in list(known.items())[:12]:
    print(f'    {nm:10s} closure={v:#x} c.f rva=0x{cf-BASE:x}  isC={b1(v,0x12)} nup={b1(v,0x13)}')

t0 = time.time(); n = 0; hits = {}; frames_ok8 = 0; frames_ok0 = 0; examples = []
while time.time() - t0 < 10.0:
    blk = rd(L + 0x28, 0x48)
    if len(blk) < 0x48: break
    top_, base_, lG_, ci_ = struct.unpack_from('<4Q', blk, 0)
    n += 1
    if not isptr(ci_) or ci_ == q(L, 0x68):
        continue
    fb = rd(ci_, 0x38)
    if len(fb) < 0x20: continue
    cbase, func, ctop, spc = struct.unpack_from('<4Q', fb, 0)
    if not isptr(func): continue
    tv = rd(func, 0x18)
    if len(tv) < 0x18: continue
    val = struct.unpack_from('<Q', tv, 0)[0]
    tt8 = struct.unpack_from('<I', tv, 8)[0]
    if tt8 == 6:
        frames_ok8 += 1
        if len(examples) < 8:
            examples.append((ci_, cbase, func, ctop, val, q(val, 0x30)))
    if isptr(cbase) and b1(cbase, 8) == 6:
        frames_ok0 += 1
    if val in known:
        nm, cf = known[val]
        hits[nm] = hits.get(nm, 0) + 1
        if hits[nm] == 1:
            print(f'  *** 命中 {nm}: ci={ci_:#x} func={func:#x} value.gc={val:#x}'
                  f'  tt(func+8)={tt8}  gt里 c.f rva=0x{cf-BASE:x}'
                  f'  闭包自身 c.f=[clo+0x30]=0x{(q(val,0x30) or 0)-BASE:x}')
print(f'\n  轮询 {n} 次：tt(func@ci+8)==6 命中 {frames_ok8} 次；tt(ci.base+8)==6 命中 {frames_ok0} 次')
if examples:
    print('  样例（ci, ci->base, ci->func, ci->top, func.value, func.value+0x30）:')
    for e in examples:
        print(f'    ci={e[0]:#x} base={e[1]:#x} func={e[2]:#x} top={e[3]:#x} value={e[4]:#x} '
              f'{"c.f rva=0x%x" % (e[5]-BASE) if in_img(e[5]) else ""}'
              f'{"  <== == 已知闭包" if e[4] in known else ""}')
print(f'  已知闭包命中统计: {hits if hits else "无（当前帧都是 Lua 闭包/其它 C 函数）"}')

# ---------- 4. L+0xe0 值守 ----------
print('\n' + '=' * 100)
print('4. L+0xe0 在 3 秒内的变化（若为调度器状态则会变）')
print('=' * 100)
pe0 = q(L, 0xe0)
vals = set(); inner = set()
t0 = time.time()
while time.time() - t0 < 3.0:
    pe = q(L, 0xe0)
    vals.add(pe)
    inner.add((q(pe, 0), q(pe, 8), q(pe, 0x10), q(pe, 0x18), q(pe, 0x20), q(pe, 0x30)))
print(f'  q(L+0xe0) 取值集合: {[hex(v) for v in vals if v is not None]}')
print(f'  {len(inner)} 种内部状态: {list(inner)[:4]}')
print(f'  L - q(L+0xe0) = 0x{L - pe0:x}')
print(f'  q(L+0x40) 与 q(L+0xe0) 相同? {pe0 == q(L, 0x40)}')
print('\n[完成]')
