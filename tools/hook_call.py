# -*- coding: utf-8 -*-
# hook_call.py — WH_GETMESSAGE 合成调用驱动（21r，用户已授权方向）
# 用法：python hook_call.py <pid> <fn_va_hex> [arg]
#   fn 缺省 = GetCurrentGraphicsAPI c.f（0 参纯读、trap-clean）
import ctypes, ctypes.wintypes as wt, struct, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
FN = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff7bff20000 + 0x3032580
ARG = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
user32 = ctypes.WinDLL('user32')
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

# 1. L + 主线程 TID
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

# 2. 注入 21r + Init(shm)（Init 从 shm+0x60 读 TID 布钩）
r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(PID),
                    '--dll', r'D:\tdsh\wow\tools\lua_probe21r.dll'],
                   capture_output=True, text=True)
base_dll = None
for line in r.stdout.splitlines():
    if 'real module base' in line:
        base_dll = int(line.split('=')[-1].strip(), 16)
assert base_dll, 'inject 失败: ' + r.stdout[-200:]
shm_va = k32.VirtualAllocEx(h, None, 0x100000, 0x3000, 0x04)
data = open(r'D:\tdsh\wow\tools\lua_probe21r.dll', 'rb').read()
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
    nm = data[noff:data.find(b'\0', noff)].decode()
    oi = struct.unpack_from('<H', data, rva2off(aord) + i * 2)[0]
    if nm == 'Init':
        init_rva = struct.unpack_from('<I', data, rva2off(afunc) + oi * 4)[0]
# 先写 TID 再 Init
wr(shm_va + 0x60, struct.pack('<Q', VM_TID))
rt = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(base_dll + init_rva), ctypes.c_void_p(shm_va), 0, None)
k32.WaitForSingleObject(ctypes.c_void_p(rt), 5000)
time.sleep(0.3)
magic = struct.unpack('<I', rd(shm_va, 4))[0]
assert magic == 0x444D4856, f'Init 未生效 magic={magic:#x}'
print(f'[+] 21r 已注入并布钩 shm={shm_va:#x}')

# 3. 写命令 + arm
wr(shm_va + 0x18, struct.pack('<Q', FN))
wr(shm_va + 0x28, struct.pack('<Q', ARG))
wr(shm_va + 0x50, struct.pack('<Q', L))
wr(shm_va + 0x30, struct.pack('<Q', 1))    # armed
print(f'[+] armed: fn={FN:#x} arg={ARG:#x}，发消息触发...')

# 4. 找游戏窗口发 WM_NULL
hwnd = user32.FindWindowW('waApplication Window', None)
print(f'[+] 游戏窗口 = {hwnd:#x}')
t0 = time.time()
fired = False
while time.time() - t0 < 8:
    st = q(shm_va + 0x30)
    if st == 2:
        fired = True
        break
    if hwnd:
        user32.PostMessageW(hwnd, 0, 0, 0)
    time.sleep(0.05)
if fired:
    print(f'[OK] 调度器已执行！eax = {q(shm_va + 0x58):#x}，耗时 {time.time()-t0:.3f}s')
else:
    print('WARN: 8s 未触发')
# 必须 disarm——armed 状态残留会在游戏下次泵消息时执行调用（8172 死因教训）
wr(shm_va + 0x30, struct.pack('<Q', 0))
print('[+] 已 disarm')
print('[完成]')
