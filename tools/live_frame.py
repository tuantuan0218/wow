# -*- coding: utf-8 -*-
# live_frame.py v2 — 活帧捕获 + 帧内重定向（修正 rsp/rcx，任意捕获点可用）
# 捕获：VM 线程在 UnitHealth_C 体内任意点（真实 VM 调用帧 + 真实分发上下文）。
# cast：patch func槽→CastSpellByID闭包、arg1→spellID；SetContext RIP=0x6965e0,
#       RSP=捕获rsp+序言delta（返回地址对齐），rcx=L。poscall 由 VM 正常收尾。
# 用法：python live_frame.py <pid> cast|dry [spellid]
import ctypes, ctypes.wintypes as wt, struct, sys, time
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
MODE = sys.argv[2] if len(sys.argv) > 2 else 'cast'
SPELLID = int(sys.argv[3]) if len(sys.argv) > 3 else 1006
UH_CF_RVA = 0x1fa7b50
CSBID_CF_RVA = 0x6965e0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()
print(f'BASE={BASE:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def wr(va, data):
    return bool(k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), None))

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

L = None
for rva in (0x828b6f8, 0x62ef4d8):
    cand = q(BASE + rva)
    if 0x100000000 < cand < 0x800000000000:
        gt = q(cand + 0x90)
        tt = rd(gt + 0x10,  1) if 0x100000000 < gt < 0x800000000000 else None
        if tt and tt[0] == 5:
            L = cand
            break
assert L, 'L 未找到'
print(f'L={L:#x}')

CSBID_CLO = None
if MODE == 'cast':
    gt = q(L, 0x90)
    node = q(gt, 0x28)
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        nb = rd(kptr + 0x20, 32)
        if nb.split(b'\x00')[0] == b'CastSpellByID':
            vptr = q(nk, 0)
            if b1(nk + 8) == 6 and q(vptr, 0x30) - BASE == CSBID_CF_RVA:
                CSBID_CLO = vptr
                break
    assert CSBID_CLO, 'CastSpellByID 闭包未找到'
    print(f'CastSpellByID 闭包 = {CSBID_CLO:#x}')

class THREADENTRY32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ThreadID', wt.DWORD),
                ('th32OwnerProcessID', wt.DWORD), ('tpBasePri', ctypes.c_long),
                ('tpDeltaPri', ctypes.c_long), ('dwFlags', wt.DWORD)]
k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
snap = k32.CreateToolhelp32Snapshot(0x4, PID)
te = THREADENTRY32(); te.dwSize = ctypes.sizeof(THREADENTRY32)
rows2 = []
ok = k32.Thread32First(snap, ctypes.byref(te))
while ok:
    if te.th32OwnerProcessID == PID:
        rows2.append(te.th32ThreadID)
    ok = k32.Thread32Next(snap, ctypes.byref(te))
k32.CloseHandle(snap)
tid_ft = []
for tid in rows2:
    ht2 = k32.OpenThread(0x1FFFFF, False, tid)
    if not ht2: continue
    ft = (wt.FILETIME * 4)()
    k32.GetThreadTimes(ht2, ctypes.byref(ft), ctypes.byref(ft, 8), ctypes.byref(ft, 16), ctypes.byref(ft, 24))
    create = struct.unpack('<Q', struct.pack('<II', ft[0].dwLowDateTime, ft[0].dwHighDateTime))[0]
    tid_ft.append((create, tid))
    k32.CloseHandle(ht2)
tid_ft.sort()
VM_TID = tid_ft[0][1]
print(f'VM 线程 = {VM_TID}')
ht = k32.OpenThread(0x1FFFFF, False, VM_TID)
assert ht

UH = BASE + UH_CF_RVA
md = Cs(CS_ARCH_X86, CS_MODE_64)

def rsp_delta(rip):
    """从 UH 入口线性扫描到 rip，累计 push/sub rsp 偏移（返回 entry_rsp - rsp@rip）"""
    code = rd(UH, rip - UH + 16)
    delta = 0
    for ins in md.disasm(code, UH_CF_RVA):
        if ins.address >= rip - BASE:
            break
        if ins.mnemonic == 'push':
            delta += 8
        elif ins.mnemonic == 'sub' and ins.op_str.startswith('rsp'):
            v = ins.op_str.split(',')[1].strip()
            delta += int(v, 16) if v.startswith('0x') else int(v)
        elif ins.mnemonic == 'pop':
            delta -= 8
    return delta

NAMES = ['Rax','Rcx','Rdx','Rbx','Rsp','Rbp','Rsi','Rdi','R8','R9','R10','R11','R12','R13','R14','R15','Rip']

def catch_uh(timeout=120):
    t0 = time.time()
    tries = 0
    while time.time() - t0 < timeout:
        if k32.SuspendThread(ctypes.c_void_p(ht)) == -1:
            return None
        buf = ctypes.create_string_buffer(0x4D0)
        struct.pack_into('<I', buf, 0x30, 0x100003)
        if not k32.GetThreadContext(ht, ctypes.byref(buf)):
            k32.ResumeThread(ctypes.c_void_p(ht)); continue
        rip = struct.unpack_from('<Q', buf, 0x78 + 16 * 8)[0]
        tries += 1
        if UH + 0x1e <= rip < UH + 0x800:
            return buf, rip, tries
        k32.ResumeThread(ctypes.c_void_p(ht))
    return None

suspended = False
try:
    got = catch_uh()
    if not got:
        print('⚠ 120s 内未捕获')
        sys.exit(1)
    buf, rip, tries = got
    suspended = True
    regs = {nm: struct.unpack_from('<Q', buf, 0x78 + i * 8)[0] for i, nm in enumerate(NAMES)}
    rsp = regs['Rsp']
    # 动态计算：序言 lea rbp,[rsp-0x3f]（此时 rsp=entry-0x20）→ entry_rsp = rbp + 0x5F
    # 比静态扫描可靠（不受分支影响），任何体内捕获点恒成立
    entry_rsp = regs['Rbp'] + 0x5F
    print(f'[捕获] 尝试 {tries} | RIP={rip-BASE:#x} rsp={rsp:#x} rbp={regs["Rbp"]:#x} entry_rsp={entry_rsp:#x}')

    ci = q(L + 0x40)
    func = q(ci, 8)
    tv = struct.unpack('<QQQ', rd(func, 24))
    print(f'ci={ci:#x} func={func:#x} TValue v={tv[0]:#x} tt={tv[1]:#x}')
    assert tv[1] & 0xFF == 6, 'func 槽不是闭包（帧异常）'
    top = q(L + 0x28)
    nargs = (top - func) // 24 - 1
    print(f'nargs={nargs}')
    assert nargs == 1, '捕获帧参数数 != 1（期望 UnitHealth(unit)）'

    nbuf = ctypes.create_string_buffer(0x4D0)
    ctypes.memmove(nbuf, buf, 0x4D0)
    if MODE == 'cast':
        bits = struct.unpack('<Q', struct.pack('<d', float(SPELLID)))[0]
        r1 = wr(func, struct.pack('<QQQ', CSBID_CLO, 6, 0))
        r2 = wr(func + 24, struct.pack('<QQQ', bits, 3, 0))
        struct.pack_into('<Q', nbuf, 0x78 + 16 * 8, BASE + CSBID_CF_RVA)   # RIP
        struct.pack_into('<Q', nbuf, 0x78 + 4 * 8, entry_rsp)              # RSP
        struct.pack_into('<Q', nbuf, 0x78 + 1 * 8, L)                      # RCX = L
        ok2 = k32.SetThreadContext(ht, ctypes.byref(nbuf))
        k32.ResumeThread(ctypes.c_void_p(ht)); suspended = False
        print(f'[CAST] func槽={r1} arg1槽={r2} RIP→{CSBID_CF_RVA:#x} RSP={entry_rsp:#x} rcx=L')
    else:
        struct.pack_into('<Q', nbuf, 0x78 + 16 * 8, UH)
        struct.pack_into('<Q', nbuf, 0x78 + 4 * 8, entry_rsp)
        struct.pack_into('<Q', nbuf, 0x78 + 1 * 8, L)
        ok2 = k32.SetThreadContext(ht, ctypes.byref(nbuf))
        k32.ResumeThread(ctypes.c_void_p(ht)); suspended = False
        print(f'[DRY] RIP→UH入口 RSP 对齐 rcx=L')
finally:
    if suspended:
        k32.ResumeThread(ctypes.c_void_p(ht))
        print('[安全网] 恢复遗留挂起')
    k32.CloseHandle(ctypes.c_void_p(ht))
print('[完成]')
