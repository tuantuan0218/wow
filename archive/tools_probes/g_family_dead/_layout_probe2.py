# -*- coding: utf-8 -*-
# _layout_probe2.py — 只读续探：CallInfo 布局、tt 真实偏移、活帧捕获、gt 闭包交叉、反汇编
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
h = k32.OpenProcess(0x0410, False, PID)
assert h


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
print(f'BASE={BASE:#x}  L={L:#x}  gt={gt:#x}')
top = q(L, 0x28); base = q(L, 0x30); ci = q(L, 0x40)
stack = q(L, 0x58); slast = q(L, 0x50); g = q(L, 0x38)
print(f'  top={top:#x} base={base:#x} stack={stack:#x} stack_last={slast:#x} l_G={g:#x}')
print(f'  stacksize(L+0x70 dword)={d4(L,0x70)}  L+0x74={d4(L,0x74)}  nCcalls(L+0x78)={struct.unpack("<H", rd(L+0x78,2))[0]}')
sp = d4(L, 0x70)
print(f'  校验: (stack_last-stack)/24={(slast-stack)/24}  stacksize-6={sp-6}  TValue 步长 24 成立? {(slast-stack)/24 == sp-6}')

print('\n' + '=' * 100)
print('A. L->ci（=q(L+0x40)）区域 dump 0x60 字节')
print('=' * 100)
body = rd(ci, 0x60)
for o in range(0, len(body), 8):
    v = struct.unpack_from('<Q', body, o)[0]
    note = ''
    if v == top: note += ' == L->top'
    if v == base: note += ' == L->base'
    if v == stack: note += ' == L->stack'
    if v == base - 0x18: note += ' == L->base-0x18 (func 槽候选)'
    if v == ci: note += ' == self'
    if v == q(L, 0x68): note += ' == L->base_ci'
    if v == q(L, 0x60): note += ' == L->end_ci'
    print(f'  ci+0x{o:02x}  {v:#018x}{note}')
print(f'  L+0x60(end_ci)={q(L,0x60):#x}  L+0x68(base_ci)={q(L,0x68):#x}')
print(f'  ci == base_ci ? {ci == q(L,0x68)}   （相等即"当前无 Lua/C 帧在跑"）')

# CallInfo 链：prev 在 +0x20?
print('\n  --- CallInfo prev 链（ci+0x20 试探）---')
c = ci
for k in range(6):
    if not isptr(c): break
    print(f'    ci[{k}]={c:#x}  base={q(c,0):#x} func={q(c,8):#x} top={q(c,0x10):#x} savedpc={q(c,0x18):#x} prev={q(c,0x20):#x}')
    c = q(c, 0x20)

print('\n' + '=' * 100)
print('B. tt 偏移实证：在 Lua 栈上按 24 字节步长扫描 tt==6 的槽')
print('=' * 100)
n_slots = (top - stack) // 24
print(f'  栈区 {stack:#x}..{top:#x}  共 {n_slots} 槽')
hit8 = hit16 = 0
for i in range(n_slots):
    s = stack + i * 24
    v = q(s); t8 = d4(s, 8); t16 = d4(s, 0x10)
    if t8 == 6:
        hit8 += 1
        cf = q(v, 0x30)
        print(f'  slot[{i}] @{s:#x}  tt@+8==6  value={v:#x} cf={cf if cf is None else hex(cf)}'
              f'{" rva=0x%x" % (cf-BASE) if in_img(cf) else " (cf 不在映像)"}  tt@+0x10={t16}')
    if t16 == 6:
        hit16 += 1
        cf = q(v, 0x30)
        print(f'  slot[{i}] @{s:#x}  tt@+0x10==6  value={v:#x} cf={cf if cf is None else hex(cf)}'
              f'{" rva=0x%x" % (cf-BASE) if in_img(cf) else ""}  tt@+8={t8}')
print(f'  统计: tt@+8==6 命中 {hit8} 个；tt@+0x10==6 命中 {hit16} 个')

print('\n' + '=' * 100)
print("C. gt 走查（strfind / UnitHealth / GetTime）→ 已知闭包集合")
print('=' * 100)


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
for nm in (b'strfind', b'UnitHealth', b'GetTime'):
    lst = walk_gt_all(nm)
    known[nm] = lst
    print(f'  {nm.decode():11s} {len(lst):3d} 副本')
    for v, cf in lst[:6]:
        print(f'      closure={v:#x} cf={cf:#x} rva={cf-BASE:#x}  clo+0x10={b1(v,0x10)} isC={b1(v,0x12)} nup={b1(v,0x13)}')
    if len(lst) > 6: print(f'      …共 {len(lst)}')

print('\n' + '=' * 100)
print('D. 活帧捕获：轮询 L->ci（只读），抓 ci != base_ci 的瞬间并 dump func TValue')
print('=' * 100)
best = None
samples = 0
t0 = time.time()
while time.time() - t0 < 6.0:
    c_now = q(L, 0x40)
    if c_now is None:
        break
    samples += 1
    if c_now != q(L, 0x68):
        best = (c_now, rd(c_now, 0x40), q(c_now, 8), q(c_now, 0), q(c_now, 0x10), rd(L, 0x100))
        break
print(f'  轮询 {samples} 次，{"捕获到活帧" if best else "始终 ci==base_ci（当前空闲）"}')
if best:
    c_now, cbody, fptr, cbase, ctop, lsnap = best
    print(f'  ci={c_now:#x} base={cbase:#x} func={fptr:#x} top={ctop:#x}')
    for o in range(0, len(cbody), 8):
        print(f'    ci+0x{o:02x}  {struct.unpack_from("<Q", cbody, o)[0]:#018x}')
    if isptr(fptr):
        val = q(fptr); tt8 = d4(fptr, 8); tt16 = d4(fptr, 0x10)
        cf = q(val, 0x30)
        print(f'  func TValue @{fptr:#x}: value={val:#x} tt@+8={tt8} tt@+0x10={tt16}')
        print(f'     closure+0x30(c.f)={cf if cf is None else hex(cf)}'
              f'{"  rva=0x%x" % (cf-BASE) if in_img(cf) else ""}')
        for nm, lst in known.items():
            for v, c2 in lst:
                if v == val:
                    print(f'     *** 匹配 {nm.decode()} closure {v:#x}')

# 用 L+0x40 作为 ci，双假设打分（func@+8 vs func@+0）
print('\n' + '=' * 100)
print('E. 双假设打分（用当前 ci）：A) func@ci+8  B) func@ci+0')
print('=' * 100)
for name, off in (('A: func@ci+0x08（flash_tap）', 8), ('B: func@ci+0x00（报告）', 0)):
    fp = q(ci, off)
    print(f'  {name}: func 指针 = {fp:#x}')
    if isptr(fp):
        val = q(fp); t8 = d4(fp, 8); t16 = d4(fp, 0x10)
        cf = q(val, 0x30)
        print(f'      TValue: value={val:#x}  tt@+8={t8}  tt@+0x10={t16}  value+0x30={cf if cf is None else hex(cf)}')
        print(f'      value 是映像内指针? {in_img(val)}   value+0x30 在映像内? {in_img(cf)}')
        print(f'      若 value 是 closure: tt@+0x10={b1(val,0x10)} isC@+0x12={b1(val,0x12)} nup@+0x13={b1(val,0x13)}')
        # 也当它是栈指针看它在栈里的相对位置
        if in_img(val) is False and val > stack - 0x2000:
            print(f'      value 疑似栈/堆指针（stack={stack:#x}）')

print('\n' + '=' * 100)
print('F. q(L+0xe0) 是什么对象')
print('=' * 100)
pe = q(L, 0xe0)
print(f'  q(L+0xe0) = {pe:#x}   L-{L-pe:#x}')
if isptr(pe):
    b = rd(pe, 0x60)
    for o in range(0, len(b), 8):
        v = struct.unpack_from('<Q', b, o)[0]
        note = ''
        if v == L: note += ' == L !'
        if in_img(v): note += ' 在映像内'
        print(f'    [{pe:#x}+0x{o:02x}]  {v:#018x}{note}')
    print(f'  [返回+0] = {q(pe,0):#x}   tt@+0x10 = {b1(pe,0x10)}')
print('\n  L 附近内存（L-0x60 .. L+0x20）:')
b = rd(L - 0x60, 0x80)
for o in range(0, len(b), 8):
    v = struct.unpack_from('<Q', b, o)[0]
    va = L - 0x60 + o
    note = '  <<< L' if va == L else ('  <<< q(L+0xe0) 指向' if va == pe else '')
    print(f'    {va:#x}  {v:#018x}{note}')
