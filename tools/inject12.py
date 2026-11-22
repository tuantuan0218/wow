# -*- coding: utf-8 -*-
# inject12.py - stealth inject: unnamed shm + DuplicateHandle + remote Init(H)
import ctypes, ctypes.wintypes as wt, struct, subprocess, sys, time, json

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 32828
DLL = sys.argv[2] if len(sys.argv) > 2 else r'D:\tdsh\wow\tools\lua_probe12.dll'
SHM_SIZE = 0x100000

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                   ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
k32.DuplicateHandle.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.POINTER(ctypes.c_void_p), wt.DWORD, wt.BOOL, wt.DWORD]
k32.CreateFileMappingW.restype = ctypes.c_void_p
k32.CreateFileMappingW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]

# 1) parse Init export RVA from DLL file
data = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', data, 0x3C)[0]
opt = pe + 24
magic = struct.unpack_from('<H', data, opt)[0]
exp_rva, exp_size = struct.unpack_from('<II', data, opt + 112)  # data dir[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
sec_off = opt + struct.unpack_from('<H', data, pe + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    name = data[o:o + 8].rstrip(b'\0')
    vs, va, rs, ro = struct.unpack_from('<IIII', data, o + 8)
    secs.append((name, va, vs, ro, rs))

def rva2off(rva):
    for name, va, vs, ro, rs in secs:
        if va <= rva < va + vs:
            return ro + (rva - va)
    return None

eoff = rva2off(exp_rva)
ed = data[eoff:eoff + 40]
nfuncs, nnames, afunc, aname, aord = struct.unpack_from('<IIIII', ed, 20)
init_rva = None
hook_rva = None
for i in range(nnames):
    noff = rva2off(struct.unpack_from('<I', data, rva2off(aname) + i * 4)[0])
    nm = data[noff:data.find(b'\0', noff)].decode()
    oi = struct.unpack_from('<H', data, rva2off(aord) + i * 2)[0]
    frva = struct.unpack_from('<I', data, rva2off(afunc) + oi * 4)[0]
    if nm == 'Init':
        init_rva = frva
    elif nm == 'HookFn':
        hook_rva = frva
print('[+] Init rva =', hex(init_rva), 'HookFn rva =', hex(hook_rva) if hook_rva else 'n/a')

# 2) allocate the shm INSIDE the game (VirtualAllocEx RW) - channel via RPM/WPM
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
hproc = k32.OpenProcess(0x043A, False, PID)
shm_va = k32.VirtualAllocEx(ctypes.c_void_p(hproc), None, SHM_SIZE, 0x3000, 0x04)
assert shm_va, 'VirtualAllocEx failed'
print('[+] remote shm @', hex(shm_va))

# 3) inject DLL (reuse inject_dll.py)
r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(PID), '--dll', DLL],
                   capture_output=True, text=True)
print(r.stdout)
base = None
for line in r.stdout.splitlines():
    if 'real module base' in line:
        base = int(line.split('=')[-1].strip(), 16)
assert base, 'inject failed'
print('[+] dll base in target:', hex(base))

# 4) CreateRemoteThread(Init, shm_va)
init_addr = base + init_rva
tid = wt.DWORD(0)
rt = k32.CreateRemoteThread(ctypes.c_void_p(hproc), None, 0, ctypes.c_void_p(init_addr),
                            ctypes.c_void_p(shm_va), 0, ctypes.byref(tid))
print('[+] remote Init thread:', hex(rt) if rt else None, 'tid', tid.value)
k32.WaitForSingleObject(ctypes.c_void_p(rt), 5000)
time.sleep(0.5)

# 5) verify via RPM
buf = ctypes.create_string_buffer(8)
got = ctypes.c_size_t(0)
k32.ReadProcessMemory(ctypes.c_void_p(hproc), ctypes.c_void_p(shm_va), buf, 8, ctypes.byref(got))
magic = struct.unpack('<Q', buf.raw[:got.value])[0]
print('[+] shm magic = 0x%x (expect 0x50524f3c)' % magic)
if magic in (0x50524F3C, 0x50524F3D, 0x50524F3E, 0x50524F40):
    json.dump({'pid': PID, 'base_dll': hex(base), 'shm': hex(shm_va),
               'hook_rva': hex(hook_rva) if hook_rva else None},
              open(r'D:\tdsh\wow\tools\probe12_state.json', 'w'))
    print('[+] STEALTH READY')
