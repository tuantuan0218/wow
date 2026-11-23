# -*- coding: utf-8 -*-
# live_ve.py — VEH+DR 断点合成调用驱动（21m DLL，用户已授权 2026-11-24）
# int1 在 UnitHealth_C 入口触发（rcx=L/rsp=entry/分发寄存器全新鲜），
# VEH 内 patch func 槽+arg1 后改 RIP → 等价于分发器调了另一个函数。零帧放弃。
# 用法：python live_ve.py <pid> cast [spellid]
import ctypes, ctypes.wintypes as wt, struct, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
SPELLID = int(sys.argv[3]) if len(sys.argv) > 3 else 1006
UH_CF_RVA = 0x1fa7b50
CSBID_CF_RVA = 0x6965e0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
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

# ---- 注入 21m（VEH DLL，用户已授权）----
r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(PID),
                    '--dll', r'D:\tdsh\wow\tools\lua_probe21n.dll'],
                   capture_output=True, text=True)
print(r.stdout[-200:])
base_dll = None
for line in r.stdout.splitlines():
    if 'real module base' in line:
        base_dll = int(line.split('=')[-1].strip(), 16)
assert base_dll, 'inject 失败'
shm_va = k32.VirtualAllocEx(h, None, 0x100000, 0x3000, 0x04)
data = open(r'D:\tdsh\wow\tools\lua_probe21n.dll', 'rb').read()
pe = struct.unpack_from('<I', data, 0x3C)[0]; opt = pe + 24
exp_rva = struct.unpack_from('<I', data, opt + 112)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
sec_off = opt + struct.unpack_from('<H', data, pe + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from('<IIII', data, o + 8)
    secs.append((va, vs, ro, rs))
eoff = None
for va, vs, ro, rs in secs:
    if va <= exp_rva < va + vs:
        eoff = ro + (exp_rva - va)
nfuncs, nnames, afunc, aname, aord = struct.unpack_from('<IIIII', data, eoff + 20)
rva2off = lambda rv: next((ro + (rv - va) for va, vs, ro, rs in secs if va <= rv < va + vs), None)
init_rva = None
for i in range(nnames):
    nptr = struct.unpack_from('<I', data, rva2off(aname) + i * 4)[0]
    noff = rva2off(nptr)
    nm = data[noff:data.find(b'\x00', noff)].decode()
    oi = struct.unpack_from('<H', data, rva2off(aord) + i * 2)[0]
    if nm == 'Init':
        init_rva = struct.unpack_from('<I', data, rva2off(afunc) + oi * 4)[0]
rt = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(base_dll + init_rva), ctypes.c_void_p(shm_va), 0, None)
k32.WaitForSingleObject(ctypes.c_void_p(rt), 5000)
time.sleep(0.3)
magic = struct.unpack('<I', rd(shm_va, 4))[0]
print(f'[+] shm @ {shm_va:#x} magic={magic:#x}')
assert magic == 0x444D4856, 'Init 未生效'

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
if True:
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

# ---- 写命令 + int3 patch（1 字节，毫秒级暴露）----
bits = struct.unpack('<Q', struct.pack('<d', float(SPELLID)))[0]
orig = rd(BASE + UH_CF_RVA, 1)
assert orig, '读 UH 入口字节失败'
print(f'[+] UH 入口原始字节 = {orig.hex()}')
wr(shm_va + 0x18, struct.pack('<Q', BASE + CSBID_CF_RVA))   # target_rip
wr(shm_va + 0x20, struct.pack('<Q', CSBID_CLO))             # closure
wr(shm_va + 0x28, struct.pack('<Q', bits))                  # arg
wr(shm_va + 0x38, struct.pack('<Q', BASE + UH_CF_RVA))      # bp_rip
wr(shm_va + 0x40, orig)                                     # orig_byte（handler 自恢复）
wr(shm_va + 0x30, struct.pack('<Q', 1))                     # state = armed
assert wr(BASE + UH_CF_RVA, b'\xCC'), 'patch int3 失败'
print('[+] int3 已布防（1 字节），等待下次 UnitHealth 调用...')
t0 = time.time()
fired = False
while time.time() - t0 < 10:
    st = q(shm_va + 0x30)
    if st == 2:
        fired = True
        print(f'[OK] VEH 已触发并重定向！耗时 {time.time()-t0:.3f}s')
        break
    time.sleep(0.002)
# 保险恢复（正常应由 handler 自恢复）
if rd(BASE + UH_CF_RVA, 1) == b'\xCC':
    wr(BASE + UH_CF_RVA, orig)
    print('[保险] int3 字节已恢复')
if not fired:
    print('WARN: 10s 未触发（角色在线？）')

t0 = time.time()
while time.time() - t0 < 10:
    st = q(shm_va + 0x30)
    if st == 2:
        print(f'[OK] VEH 已触发并重定向！耗时 {time.time()-t0:.2f}s')
        break
    time.sleep(0.05)
else:
    print('WARN: 10s 未触发（角色在线？）')
print('[完成]')
