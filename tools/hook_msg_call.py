# -*- coding: utf-8 -*-
# hook_msg_call.py — WH_GETMESSAGE 完整合成调用驱动（21s，用户已授权方向）
# 用法：python hook_msg_call.py <pid> [fn_va_hex] [arg] [mode] [closure_hex]
#   缺省 fn = GetCurrentGraphicsAPI c.f（0 参纯读，mode 0）
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
BASE = 0x7ff7bff20000
FN = int(sys.argv[2], 16) if len(sys.argv) > 2 and sys.argv[2] != '0' else BASE + 0x3032580
ARG = 0
if len(sys.argv) > 3:
    _a = sys.argv[3]
    if '.' in _a or 'e' in _a.lower():
        ARG = struct.unpack('<Q', struct.pack('<d', float(_a)))[0]
    else:
        ARG = int(_a, 0)
MODE = int(sys.argv[4]) if len(sys.argv) > 4 else 0
CLOSURE_NAME = sys.argv[5] if len(sys.argv) > 5 else ''
CLOSURE = int(sys.argv[6], 16) if len(sys.argv) > 6 else 0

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

# 1. L（主 VM 优先）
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

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

if MODE == 1 and CLOSURE_NAME and not CLOSURE:
    gt = q(L, 0x90)
    node = q(gt, 0x28)
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        nb = rd(kptr + 0x20, 32)
        if nb.split(bytes([0]))[0] == CLOSURE_NAME.encode():
            vptr = q(nk, 0)
            if b1(nk + 8) == 6:
                CLOSURE = vptr
                break
    assert CLOSURE, f'{CLOSURE_NAME} 闭包未找到'
    print(f'闭包 {CLOSURE_NAME} = {CLOSURE:#x}')

# 2. 命名共享内存
k32.CreateFileMappingW.restype = ctypes.c_void_p
k32.CreateFileMappingW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.DWORD, wt.LPCWSTR]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
hmap = k32.CreateFileMappingW(ctypes.c_void_p(-1), None, 0x04, 0, 0x1000, 'Local' + chr(92) + 'PB21S')
assert hmap, 'CreateFileMappingW fail'
view = k32.MapViewOfFile(hmap, 0x02 | 0x04, 0, 0, 0x1000)
assert view, 'MapViewOfFile fail'
SHM = (ctypes.c_uint64 * 512).from_address(view)
ctypes.memmove(ctypes.c_void_p(view), b'\x00' * 0x1000, 0x1000)
struct.pack_into('<Q', SHM, 0, 0x444D4856)
struct.pack_into('<Q', SHM, 0x18, FN)
struct.pack_into('<Q', SHM, 0x28, ARG)
struct.pack_into('<Q', SHM, 0x48, MODE)
struct.pack_into('<Q', SHM, 0x50, L)
struct.pack_into('<Q', SHM, 0x60, CLOSURE)
print(f'[+] 共享内存就绪 view={view:#x} fn={FN:#x} mode={MODE}')

# 3. 主线程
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

# 4. 外布钩（Windows 自动把 21s 注入目标）
k32.LoadLibraryW.restype = ctypes.c_void_p
k32.LoadLibraryW.argtypes = [wt.LPCWSTR]
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
hmod = k32.LoadLibraryW(r'D:\tdsh\wow\tools\lua_probe21t.dll')
assert hmod, 'LoadLibrary 21s fail'
proc = k32.GetProcAddress(hmod, b'msg_hook')
assert proc, 'msg_hook 导出缺失'
HCB = ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_int, wt.WPARAM, wt.LPARAM)
hook = user32.SetWindowsHookExW(3, ctypes.cast(proc, HCB), ctypes.c_void_p(hmod), VM_TID)
assert hook, f'SetWindowsHookExW fail err={k32.GetLastError()}'
print(f'[+] 外布钩完成 hook={hook:#x}')

# 5. arm + 泵消息 + 轮询
struct.pack_into('<Q', SHM, 0x30, 1)   # armed
hwnd = user32.FindWindowW('waApplication Window', None)
t0 = time.time()
fired = False
while time.time() - t0 < 15:
    st = struct.unpack_from('<Q', SHM, 0x30)[0]
    if st == 2:
        fired = True
        break
    if hwnd:
        user32.PostMessageW(hwnd, 0, 0, 0)
    time.sleep(0.03)
result = struct.unpack_from('<Q', SHM, 0x58)[0] if fired else None
struct.pack_into('<Q', SHM, 0x30, 0)   # disarm
user32.UnhookWindowsHookEx(hook)
if fired:
    print(f'[OK] 主线程调度器已执行！eax = {result:#x}，耗时 {time.time()-t0:.3f}s')
    # RET TValue（+0x70 v / +0x78 tt，21t 捕获）
    rv, rtt = struct.unpack_from('<Q', SHM, 0x70)[0], struct.unpack_from('<Q', SHM, 0x78)[0] & 0xFF
    extra = f' RET: v={rv:#x} tt={rtt}'
    if rtt == 3:
        extra += f' (number {struct.unpack("<d", struct.pack("<Q", rv))[0]})'
    print(extra)
else:
    print('WARN: 15s 未触发')
print('[完成]')
