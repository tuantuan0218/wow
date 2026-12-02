# -*- coding: utf-8 -*-
# _layout_probe5.py — 只读收尾2：index2adr 伪索引全程、令牌守卫中的 0x42bf0d0 用法、L+0xe0 对象画像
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
gt = q(L, 0x90); G = q(L, 0x38); ci = q(L, 0x40)
pe = q(L, 0xe0)
print(f'BASE={BASE:#x}  L={L:#x}  G={G:#x}  gt={gt:#x}  ci={ci:#x}  q(L+0xe0)={pe:#x}')
print(f'L+0x10 = {q(L,0x10):#x}  → 低字节 {b1(L,0x10)} (LUA_TTHREAD=8?)  marked={b1(L,0x11):#x}')

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86


def dis(rva, n, label='', note_off=None):
    va = BASE + rva
    data = rd(va, n)
    print(f'\n--- rva 0x{rva:x} ({len(data)}B)  {label}')
    for i in md.disasm(data, va):
        mark = ''
        if i.mnemonic.startswith('ret'): mark = '   <== RET'
        elif i.mnemonic in ('call', 'jmp', 'je', 'jne', 'jg', 'jle', 'jl', 'jge', 'jae', 'jb') and i.operands \
                and i.operands[0].type == X.X86_OP_IMM:
            mark = f'   -> {i.operands[0].imm:#x} (rva 0x{i.operands[0].imm - BASE:x})'
        elif i.mnemonic == 'int3': mark = '   <== int3'
        star = ''
        if note_off and i.address - va in note_off:
            star = '   <<<<<< ' + note_off[i.address - va]
        print(f'  +0x{i.address - va:03x}  {i.mnemonic:<9} {i.op_str}{mark}{star}')


print('\n' + '=' * 100)
print('① 0x42bf270 真·index2adr：伪索引常量与 upvalue 路径')
print('=' * 100)
dis(0x42bf270, 0x130,
    'index2adr(L, idx)',
    {0x02: 'idx>0: base+24*idx-24, 与 L->top 比较 → nilobject 兜底',
     0x032: 'idx<=0 分支: cmp idx, -10000 (0xffffd8f0)',
     0x04e: 'r9d = -10002 (0xffffd8ee)',
     0x05d: 'cmp idx, -10001 (0xffffd8ef)',
     0x065: 'cmp idx, -10000 (0xffffd8f0)',
     0x06d: '>> rax = [L+0x40]  ← L->ci (实证 ci@0x40)',
     0x074: '>> rcx = [rax+8]   ← ci->func (实证 func@ci+8)',
     0x078: '>> r8 = [rcx]      ← curr_func = func.TValue.value.gc',
     0x07b: '>> movzx eax, byte [r8+0x13]  ← nupvalues'})

print('\n' + '=' * 100)
print('② 0x42c2630 令牌守卫：0x42bf0d0 的用法')
print('=' * 100)
dis(0x42c2630, 0x100, 'precallC token guard', {0x013: 'call 0x4423770(L+0x18) 取加密令牌'})
print('\n  0x42c2630 区段扫描 call 0x42bf0d0:')
data = rd(BASE + 0x42c2630, 0x200)
for i in md.disasm(data, BASE + 0x42c2630):
    if i.mnemonic == 'call' and i.operands and i.operands[0].type == X.X86_OP_IMM \
            and i.operands[0].imm == BASE + 0x42bf0d0:
        print(f'    +0x{i.address - (BASE + 0x42c2630):03x}  call 0x42bf0d0   (rva 0x{i.address - BASE:x})')

print('\n' + '=' * 100)
print('③ 0x42bf0d0 邻居：它是个 8 字节 getter，后面是另一个函数')
print('=' * 100)
dis(0x42bf0c0, 0x60, '含 0x42bf0d0 的上下文')

print('\n' + '=' * 100)
print('④ 0x42c11c0 (lua_pushvalue) 中 0x42bf0d0 后的比较')
print('=' * 100)
dis(0x42c11c0, 0x80, 'lua_pushvalue', {0x012: 'call index2adr(0x42bf270)', 0x052: 'call 0x42bf0d0'})

print('\n' + '=' * 100)
print('⑤ q(L+0xe0) 对象画像')
print('=' * 100)
print(f'  pe = {pe:#x}   L-pe = 0x{L - pe:x}  -> pe+0x38 == L ? {pe + 0x38 == L}')
b = rd(pe - 0x60, 0xA0)
print(f'  dump {pe-0x60:#x} .. {pe+0x40:#x}:')
for o in range(0, len(b), 8):
    v = struct.unpack_from('<Q', b, o)[0]
    va = pe - 0x60 + o
    tag = ''
    if va == pe: tag = '  <<< pe (q(L+0xe0))'
    if va == L: tag = '  <<< L'
    if in_img(v): tag += '  在映像内'
    print(f'    {va:#x}  {v:#018x}{tag}')
print(f'\n  0x42bf0d0(L) 返回 pe；调用方用法:')
print(f'    [pe+0x00] = {q(pe,0):#x}   （0x42c11c0/0x68a070 都读 [rax]）')
print(f'    [pe+0x08] = {q(pe,8):#x}   （0x42c11c0: cmp dword [rax+8], 0）')
print(f'    若把 pe 当 ci 解: ci->base=[pe+0]={q(pe,0):#x}  ci->func=[pe+8]={q(pe,8):#x}')
print(f'      ci->func 是合法 TValue*? {isptr(q(pe,8))}  → 显然是垃圾（0x100000001）')
print(f'    若把 pe 当 lua_State* 解: [pe+0x90]={q(pe,0x90):#x} [pe+0x40]={q(pe,0x40):#x}')

print('\n  扫描 L..L+0x200 里有没有指向 pe 的槽（是否被别处引用）:')
sc = rd(L, 0x200)
for o in range(0, len(sc) - 7, 8):
    v = struct.unpack_from('<Q', sc, o)[0]
    if v == pe:
        print(f'    L+0x{o:03x} == pe  ← 就是 0xe0 这个槽自身' if o == 0xe0 else f'    L+0x{o:03x} == pe')

print('\n' + '=' * 100)
print('⑥ 其它 lua_State（协程）：找 G->rootgc，比对各自 +0xe0')
print('=' * 100)
for goff in range(0, 0x60, 8):
    rg = q(G, goff)
    if not isptr(rg):
        continue
    obj = rg; seen = 0; threads = []
    while isptr(obj) and seen < 200000:
        if b1(obj, 0x10) == 8:      # 本 build: GC tt @+0x10
            threads.append(obj)
        obj = q(obj, 0)
        seen += 1
    if len(threads) >= 2:
        print(f'  G+0x{goff:02x} = {rg:#x}  遍历 {seen} 对象, THREAD {len(threads)}')
        for t in threads[:10]:
            e0 = q(t, 0xe0)
            print(f'    L={t:#x} t-L=0x{t-L:x} [t+0x40](ci)={q(t,0x40):#x} [t+0xe0]={e0:#x}'
                  f'{"  == t-0x38" if e0 == t - 0x38 else ""}')
        break
else:
    print('  （未找到 rootgc：G 布局与 Lua5.1 有差异，跳过）')

print('\n[完成]')
