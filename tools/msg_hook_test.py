# -*- coding: utf-8 -*-
# msg_hook_test.py — WH_GETMESSAGE 主线程执行权测试（用户已授权方向）
# Windows 会自动把钩子 DLL 加载进目标进程；钩子在主线程消息分发时执行。
# 用法：python msg_hook_test.py <pid> <dur_sec>
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
k32 = ctypes.WinDLL('kernel32')
user32 = ctypes.WinDLL('user32')
psapi = ctypes.WinDLL('psapi')

WH_GETMESSAGE = 3
HCB = (ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_int, wt.WPARAM, wt.LPARAM))

# 加载 DLL（本进程）拿钩子过程地址
k32.LoadLibraryW.restype = ctypes.c_void_p
k32.LoadLibraryW.argtypes = [wt.LPCWSTR]
hmod = k32.LoadLibraryW(r'D:\tdsh\wow\tools\lua_probe21q.dll')
assert hmod, 'LoadLibrary fail'
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
hook_proc = k32.GetProcAddress(hmod, b'msg_hook')
assert hook_proc, 'GetProcAddress fail'
# g_fired 的 RVA（本进程基址 + RVA 读取用）
data = open(r'D:\tdsh\wow\tools\lua_probe21q.dll', 'rb').read()
G_FIRED_RVA = 0x7028

# 目标进程主线程（创建最早）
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

# 布钩子（线程特定，指向目标线程）
hook = user32.SetWindowsHookExW(WH_GETMESSAGE, ctypes.cast(hook_proc, HCB), ctypes.c_void_p(hmod), VM_TID)
if not hook:
    print(f'SetWindowsHookExW 失败 err={k32.GetLastError()}')
    sys.exit(1)
print(f'[+] 钩子已布（hook={hook:#x}，目标 TID {VM_TID}）——Windows 应已把 21q 注入目标进程')

# 找目标进程里 21q 的基址（读 g_fired 用）
def find_target_base():
    hproc = k32.OpenProcess(0x0410, False, PID)
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 1024)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(hproc, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 0x03)
    n = need.value // ctypes.sizeof(ctypes.c_void_p)
    names = (wt.WCHAR * 260)()
    for i in range(n):
        psapi.GetModuleFileNameExW(hproc, ctypes.c_void_p(mods[i]), names, 260)
        if 'lua_probe21q' in names.value:
            return mods[i]
    return None

# 泵消息触发（PostMessage 到目标线程的窗口）+ 轮询
t0 = time.time()
fired_prev = 0
target_base = None
while time.time() - t0 < DUR:
    time.sleep(0.2)
    target_base = find_target_base()
    if target_base:
        hproc = k32.OpenProcess(0x0410, False, PID)
        buf = ctypes.create_string_buffer(8); got = ctypes.c_size_t(0)
        if k32.ReadProcessMemory(hproc, ctypes.c_void_p(target_base + G_FIRED_RVA), buf, 8, ctypes.byref(got)):
            fired = struct.unpack('<Q', buf.raw[:8])[0]
            if fired != fired_prev:
                fired_prev = fired
                print(f'[fire] g_fired = {fired}')
            if fired > 0:
                break
user32.UnhookWindowsHookEx(hook)
if fired_prev:
    print(f'[OK] 消息钩子在目标进程主线程触发！g_fired={fired_prev} 21q基址={target_base:#x}')
else:
    print('WARN: 钩子未触发')
