# -*- coding: utf-8 -*-
# isolate_test.py <pid> — 隔离检测通道：Phase A 只改 .data 槽（T0），不动 c.f
# 存活 120s = .data 槽未被监控 → 死因在 c.f/VM 路径；死 = .data 槽被监控
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, subprocess

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 33376
BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff6e6000000
GADGET_RVA = 0x44d503d
DATA_SLOT_RVA = 0x5f7dbc0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
h = k32.OpenProcess(0x043A, False, PID)
assert h

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def wr(va, data):
    return bool(k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), None))

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def game_alive():
    k32.OpenProcess.restype = ctypes.c_void_p
    hh = k32.OpenProcess(0x0410, False, PID)
    if not hh:
        return False
    k32.CloseHandle(ctypes.c_void_p(hh)) if hasattr(k32, 'CloseHandle') else None
    return True

# 注入 probe19（只为拿 T0 地址；本测试不 arm c.f）
DLL = r'D:\tdsh\wow\tools\lua_probe19b.dll'
data = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', data, 0x3C)[0]
opt = pe + 24
exp_rva = struct.unpack_from('<I', data, opt + 112)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
sec_off = opt + struct.unpack_from('<H', data, pe + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from('<IIII', data, o + 8)
    secs.append((va, vs, ro, rs))
def rva2off(rva):
    for va, vs, ro, rs in secs:
        if va <= rva < va + vs:
            return ro + (rva - va)
eoff = rva2off(exp_rva)
nfuncs, nnames, afunc, aname, aord = struct.unpack_from('<IIIII', data, eoff + 20)
init_rva = t0_rva = gett0_rva = None
for i in range(nnames):
    noff = rva2off(struct.unpack_from('<I', data, rva2off(aname) + i * 4)[0])
    nm = data[noff:data.find(b'\0', noff)].decode()
    oi = struct.unpack_from('<H', data, rva2off(aord) + i * 2)[0]
    frva = struct.unpack_from('<I', data, rva2off(afunc) + oi * 4)[0]
    if nm == 'Init':
        init_rva = frva
    elif nm == 'GetT0':
        gett0_rva = frva

r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(PID), '--dll', DLL],
                   capture_output=True, text=True)
base_dll = None
for line in r.stdout.splitlines():
    if 'real module base' in line:
        base_dll = int(line.split('=')[-1].strip(), 16)
assert base_dll, 'inject failed'
shm_va = k32.VirtualAllocEx(h, None, 0x100000, 0x3000, 0x04)
rt = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(base_dll + init_rva), ctypes.c_void_p(shm_va), 0, None)
k32.WaitForSingleObject(ctypes.c_void_p(rt), 5000)
time.sleep(0.5)
magic = struct.unpack('<Q', rd(shm_va, 8))[0]
assert magic == 0x50524F43, hex(magic)
print('[+] probe19 ready, shm', hex(shm_va))

# 远程调 GetT0：把 T0 地址写进 shm+0x20
rt2 = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(base_dll + gett0_rva), None, 0, None)
k32.WaitForSingleObject(ctypes.c_void_p(rt2), 5000)
time.sleep(0.3)
T0_VA = q(shm_va + 0x20)
print('[+] T0 =', hex(T0_VA))
assert T0_VA, 'GetT0 failed'

slot_va = BASE + DATA_SLOT_RVA
orig = q(slot_va)
print('[+] Phase A: .data 槽', hex(slot_va), '原值', hex(orig), '-> T0')
wr(slot_va, struct.pack('<Q', T0_VA))

t0 = time.time()
alive_last = True
while time.time() - t0 < 120:
    time.sleep(2)
    cur = q(slot_va)
    alive = game_alive()
    hb = struct.unpack('<I', rd(shm_va + 8, 4))[0] if q(shm_va) else -1
    if not alive:
        print(f'[{time.time()-t0:5.1f}s] 游戏死亡（.data 槽篡改被检测）')
        sys.exit(2)
    if cur != T0_VA:
        print(f'[{time.time()-t0:5.1f}s] 槽被外部改回 {hex(cur)}（反作弊自动恢复/清洗！）')
        sys.exit(3)
    if time.time() - t0 > 118:
        print(f'[120s] 存活，槽仍 = T0，keepalive hb={hb} —— .data 槽篡改未被检测')
# 还原
wr(slot_va, struct.pack('<Q', orig))
print('[+] 槽已还原，Phase A 通过')
