# -*- coding: utf-8 -*-
# hook_runscript.py — RunScript 全链测试：共享内存伪造 TString + 帧手术 + 全局变量验证
# 用法：python hook_runscript.py <pid> [script]
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
SCRIPT = (sys.argv[2] if len(sys.argv) > 2 else 'PB21MARK = 42').encode() + b'\x00'
BASE = 0x7ff7bff20000
RUNSCRIPT_CF = BASE + 0x13a74f0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
user32 = ctypes.WinDLL('user32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess fail'

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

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
        tt = rd(gt + 0x10, 1) if 0x100000000 < gt < 0x800000000000 else None
        if tt and tt[0] == 5:
            L = cand
            break
assert L, 'L 未找到'
print(f'L={L:#x}')

def gt_walk_closure(name):
    gt = q(L, 0x90)
    node = q(gt, 0x28)
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        nb = rd(kptr + 0x20, 32)
        if nb.split(bytes([0]))[0] == name.encode():
            vptr = q(nk, 0)
            if b1(nk + 8) == 6:
                return vptr
    return None

RUNSCRIPT_CLO = gt_walk_closure('RunScript')
assert RUNSCRIPT_CLO, 'RunScript 闭包未找到'
print(f'RunScript 闭包 = {RUNSCRIPT_CLO:#x}')

# 共享内存
k32.CreateFileMappingW.restype = ctypes.c_void_p
k32.CreateFileMappingW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.DWORD, wt.LPCWSTR]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
hmap = k32.CreateFileMappingW(ctypes.c_void_p(-1), None, 0x04, 0, 0x1000, 'Local' + chr(92) + 'PB21S')
view = k32.MapViewOfFile(hmap, 0x02 | 0x04, 0, 0, 0x1000)
SHM = (ctypes.c_uint64 * 512).from_address(view)
ctypes.memmove(ctypes.c_void_p(view), b'\x00' * 0x1000, 0x1000)

# 主线程
class THREADENTRY32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ThreadID', wt.DWORD),
                ('th32OwnerProcessID', wt.DWORD), ('tpBasePri', ctypes.c_long),
                ('tpDeltaPri', ctypes.c_long), ('dwFlags', wt.DWORD)]
k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
snap = k32.CreateToolhelp32Snapshot(0x4, PID)
te = THREADENTRY32(); te.dwSize = ctypes.sizeof(THREADENTRY32)
rows = []
ok = k32.Thread32First(snap, ctypes.byref(te))
while ok:
    if te.th32OwnerProcessID == PID:
        rows.append(te.th32ThreadID)
    ok = k32.Thread32Next(snap, ctypes.byref(te))
k32.CloseHandle(snap)
tid_ft = []
for tid in rows:
    ht2 = k32.OpenThread(0x1FFFFF, False, tid)
    if not ht2: continue
    ft = (wt.FILETIME * 4)()
    k32.GetThreadTimes(ht2, ctypes.byref(ft), ctypes.byref(ft, 8), ctypes.byref(ft, 16), ctypes.byref(ft, 24))
    create = struct.unpack('<Q', struct.pack('<II', ft[0].dwLowDateTime, ft[0].dwHighDateTime))[0]
    tid_ft.append((create, tid))
    k32.CloseHandle(ht2)
tid_ft.sort()
VM_TID = tid_ft[0][1]
print(f'主线程 = {VM_TID}')

# 外布钩（21t）
k32.LoadLibraryW.restype = ctypes.c_void_p
k32.LoadLibraryW.argtypes = [wt.LPCWSTR]
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
hmod = k32.LoadLibraryW(r'D:\tdsh\wow\tools\lua_probe21t.dll')
proc = k32.GetProcAddress(hmod, b'msg_hook')
HCB = ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_int, wt.WPARAM, wt.LPARAM)
hook = user32.SetWindowsHookExW(3, ctypes.cast(proc, HCB), ctypes.c_void_p(hmod), VM_TID)
assert hook, '布钩失败'
hwnd = user32.FindWindowW('waApplication Window', None)

# 触发 lazy_init（发几条消息让 DLL 写回视图地址）
struct.pack_into('<Q', SHM, 0x30, 0)
for _ in range(10):
    user32.PostMessageW(hwnd, 0, 0, 0)
    time.sleep(0.05)
    if SHM[14]:
        break
GAME_VIEW = SHM[14]
assert GAME_VIEW, '21t 未写回视图地址（钩子未触发？）'
print(f'[+] 游戏侧视图 = {GAME_VIEW:#x}')

# 构造 TString @ +0x800：next=0,?=0,tt4+hash0,len,data
ts_off = 0x800
struct.pack_into('<Q', SHM, ts_off // 8 + 0, 0)                 # next
struct.pack_into('<Q', SHM, ts_off // 8 + 1, 0)                 # ?
struct.pack_into('<Q', SHM, ts_off // 8 + 2, 4)                 # tt=4 + hash=0
struct.pack_into('<Q', SHM, ts_off // 8 + 3, len(SCRIPT) - 1)   # len（不含 \0）
# data 写在 +0x820 起
ctypes.memmove(ctypes.c_void_p(view + 0x820), SCRIPT, len(SCRIPT))
TS_ADDR = GAME_VIEW + ts_off
print(f'[+] TString @ {TS_ADDR:#x}（len={len(SCRIPT)-1}）')

# arm：mode 1，fn=RunScript cf，closure=RunScript 闭包，arg=TString TValue
struct.pack_into('<Q', SHM, 0x18, RUNSCRIPT_CF)
struct.pack_into('<Q', SHM, 0x28, TS_ADDR)      # arg = TValue.v（tt 由 DLL 写 4？）
# DLL do_call 写 tv_arg = {arg, 3, 0}——tt=3(number)！需要 tt=4(string)
# → 用 mode 1 的 tv_arg 硬编码 3 不行，改走：直接改 DLL？不——用 SHM 传 tt：
# 临时方案：DLL 写死 tt=3。RunScript 收到 number 会报错。
# 所以这里 hack：把 m[5] 的 tt 由 DLL 决定——检查 21t 源码后再定
struct.pack_into('<Q', SHM, 0x48, 1)
struct.pack_into('<Q', SHM, 0x50, L)
struct.pack_into('<Q', SHM, 0x60, RUNSCRIPT_CLO)
struct.pack_into('<Q', SHM, 0x68, 4)   # arg tt = 4 (string)

# ⚠ 21t 的 tv_arg tt 硬编码 3（number）——string 需 tt=4。先发一版看 eax（预期报错路径）
struct.pack_into('<Q', SHM, 0x30, 1)
t0 = time.time()
fired = False
while time.time() - t0 < 10:
    if SHM[6] == 2:
        fired = True
        break
    user32.PostMessageW(hwnd, 0, 0, 0)
    time.sleep(0.03)
result = SHM[11] if fired else None
SHM[6] = 0
user32.UnhookWindowsHookEx(hook)
print(f'{"[OK]" if fired else "[WARN]"} fired={fired} eax={result:#x}' if fired else 'WARN: 未触发')

# 验证全局变量
time.sleep(1)
gt = q(L, 0x90)
node = q(gt, 0x28)
mark = None
for i in range(1 << 18):
    nk = node + i * 48
    kptr = q(nk, 24)
    if not (0x100000000 < kptr < 0x800000000000): continue
    if b1(kptr + 0x10) not in (4, 20): continue
    nb = rd(kptr + 0x20, 32)
    if nb.split(bytes([0]))[0] == b'PB21MARK':
        vptr = q(nk, 0)
        mark = struct.unpack('<d', struct.pack('<Q', q(nk + 24 - 24, 0)))[0] if False else q(vptr, 0)
        break
print(f'PB21MARK = {mark}')
print('[完成]')
