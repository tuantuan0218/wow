# -*- coding: utf-8 -*-
# _layout_probe6.py — 只读终验：CallInfo prev@+0x30 链、func 槽相对 base、L+0xe0 跨线程共享与不变性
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
G = q(L, 0x38); gt = q(L, 0x90); base_ci = q(L, 0x68); end_ci = q(L, 0x60)
size_ci = d4(L, 0x74)
print(f'BASE={BASE:#x} L={L:#x} G={G:#x}')
print(f'base_ci={base_ci:#x} end_ci={end_ci:#x} size_ci={size_ci}')
cs = (end_ci - base_ci) // (size_ci - 1)
print(f'sizeof(CallInfo) = {(end_ci-base_ci)/(size_ci-1):.3f} → 0x{cs:x}（Lua 5.1: end_ci = base_ci + (size_ci-1)*sizeof）')
print(f'校验 0x{cs:x}*{size_ci-1} = 0x{cs*(size_ci-1):x}  == end_ci-base_ci 0x{end_ci-base_ci:x} ? {cs*(size_ci-1) == end_ci-base_ci}')

# ---------- 1. 全部 lua_State 的 +0xe0 ----------
print('\n' + '=' * 100)
print('1. G->rootgc 遍历：所有 THREAD 的 +0xe0 是否共享同一对象、对象内容')
print('=' * 100)
rg = q(G, 0x28)
obj = rg; threads = []; seen = 0
while isptr(obj) and seen < 400000:
    if b1(obj, 0x10) == 8:
        threads.append(obj)
    obj = q(obj, 0)
    seen += 1
print(f'  rootgc(@G+0x28)={rg:#x}  遍历 {seen} 对象, THREAD {len(threads)}')
e0s = {}
for t in threads:
    e = q(t, 0xe0)
    e0s.setdefault(e, []).append(t)
for e, ts in e0s.items():
    print(f'  [L+0xe0] = {e:#x}  被 {len(ts)} 个 state 共享: {[hex(x) for x in ts[:4]]}')
    print(f'      本 L 在此组? {L in ts}   t-e 的差: {[hex(t-e) if isinstance(e,int) else None for t in ts[:4]]}')
print(f'  各 state 的 +0xe0 是否全等: {len(e0s) == 1}')
if len(e0s) == 1:
    pe = list(e0s)[0]
    print(f'\n  共享对象 {pe:#x} 内容 0x80 字节:')
    b = rd(pe, 0x80)
    for o in range(0, len(b), 4):
        v = struct.unpack_from('<I', b, o)[0]
        if v:
            print(f'    +0x{o:02x}  dword={v:#010x}')
    print('    （上面只列非零 dword）')
    print(f'  该对象 +0x08 dword={d4(pe,8)}  +0x0c byte={b1(pe,0xc)}  +0x20={q(pe,0x20):#x}  +0x28={q(pe,0x28):#x}')

# ---------- 2. 活跃帧 + prev 链 ----------
print('\n' + '=' * 100)
print('2. 活跃帧 + CallInfo prev(@+0x30) 链（每帧验证 func@ci+8, func==ci->base-0x18）')
print('=' * 100)
snap = None
t0 = time.time()
while time.time() - t0 < 6.0:
    b = rd(L + 0x28, 0x40)
    if len(b) >= 0x18:
        top_, base_, lG_, ci_ = struct.unpack_from('<4Q', b, 0)
        if isptr(ci_) and ci_ != q(L, 0x68):
            fb = rd(ci_, 0x38)
            if len(fb) >= 0x38:
                cb, fn, ct, spc = struct.unpack_from('<4Q', fb, 0)
                if isptr(fn) and b1(fn, 8) == 6:
                    snap = (ci_, top_, base_, cb, fn, ct, spc, struct.unpack_from('<Q', fb, 0x30)[0])
                    break
if snap:
    ci_, top_, base_, cb, fn, ct, spc, prev = snap
    print(f'  活跃帧 ci={ci_:#x}  L->top={top_:#x} L->base={base_:#x}')
    c = ci_; k = 0
    while isptr(c) and k < 10:
        bb = rd(c, 0x38)
        if len(bb) < 0x38: break
        cbase, cfunc, ctop, cspc = struct.unpack_from('<4Q', bb, 0)
        nres = struct.unpack_from('<i', bb, 0x20)[0]
        status = struct.unpack_from('<B', bb, 0x24)[0]
        cp = struct.unpack_from('<Q', bb, 0x30)[0]
        v = q(cfunc, 0); tt = b1(cfunc, 8)
        cf = q(v, 0x30) if isptr(v) else None
        print(f'    ci[{k}]={c:#x}')
        print(f'        +0x00 base={cbase:#x}   +0x08 func={cfunc:#x}   +0x10 top={ctop:#x}')
        print(f'        +0x18 savedpc={cspc:#x}  +0x20 nresults={nres} +0x24 status={status}  +0x30 prev={cp:#x}')
        print(f'        func TValue: value={v if v is None else hex(v)} tt@+8={tt}'
              f'{"  <== LUA_TFUNCTION ✓" if tt == 6 else ""}'
              f'{"   C 闭包 c.f rva=0x%x" % (cf-BASE) if in_img(cf) else ""}')
        print(f'        func == base-0x18 ? {cfunc == cbase - 0x18}   （Lua5.1: ci->func = ci->base - 1 槽）')
        print(f'        反证 func@ci+0 = {cbase:#x}: tt@+8={b1(cbase, 8)} {"(!=6)" if b1(cbase, 8) != 6 else ""}')
        if cp == c: break
        c = cp; k += 1
    print(f'    链终点 == base_ci(=q(L+0x68)={base_ci:#x}) ? {c == base_ci}')
else:
    print('  未捕获活跃帧（当前空闲，ci==base_ci）')

# ---------- 3. L+0xe0 稳定性 3 秒 ----------
print('\n' + '=' * 100)
print('3. L+0xe0 与相关槽 3 秒采样（看是否变化/是否等于 ci）')
print('=' * 100)
s = set()
t0 = time.time()
while time.time() - t0 < 3.0:
    s.add((q(L, 0x40), q(L, 0xe0), q(L, 0x68)))
print(f'  采样 {len(s)} 种 (ci, q(L+0xe0), base_ci) 组合；样例:')
for x in list(s)[:5]:
    print(f'    ci={x[0]:#x}  q(L+0xe0)={x[1]:#x}  base_ci={x[2]:#x}  ci==q(L+0xe0)? {x[0]==x[1]}')
print(f'  结论: q(L+0xe0) 恒等于常量? {len(set(x[1] for x in s)) == 1}')
print(f'        q(L+0xe0) == ci 出现过? {any(x[0] == x[1] for x in s)}')
print('\n[完成]')
