# -*- coding: utf-8 -*-
# auto_b4.py - full B4 bootstrap after game (re)start:
# 1) wait for real game (WS>1.5GB)  2) inject probe10+probe11
# 3) passive L relocation via dispatcher home-space anchor (normal UI Lua
#    traffic triggers dispatcher 0x42c36c0; retaddr 0x42c2ca5 +8 = saved rcx = L)
# 4) set L in probe11, report ready
import ctypes, ctypes.wintypes as wt, struct, json, time, subprocess, sys

SHM10 = 0x800000
STACK_MAX = 0x3000
REC_SIZE = 0x20 + STACK_MAX

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]

def find_game():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
        "Get-Process Wow -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64 | ConvertTo-Json"],
        capture_output=True, text=True).stdout
    if not out.strip():
        return None
    procs = json.loads(out)
    if isinstance(procs, dict):
        procs = [procs]
    procs = [p for p in procs if p['WorkingSet64'] > 1_500_000_000]
    if not procs:
        return None
    return max(procs, key=lambda x: x['WorkingSet64'])['Id']

def get_base(h):
    hmod = wt.HMODULE(); need = wt.DWORD(0)
    if not psapi.EnumProcessModules(ctypes.c_void_p(h), ctypes.byref(hmod), ctypes.sizeof(hmod), ctypes.byref(need)):
        return None
    return hmod.value

print('[*] waiting for game...', flush=True)
pid = None
while not pid:
    pid = find_game()
    time.sleep(5)
h = k32.OpenProcess(0x0410, False, pid)
BASE = get_base(h)
print('[+] game pid=%d base=%s' % (pid, hex(BASE)), flush=True)

def inject(dll):
    r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(pid), '--dll', dll],
                       capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr, flush=True)
    return 'module base' in r.stdout

print('[*] injecting probes...', flush=True)
ok10 = inject(r'D:\tdsh\wow\tools\lua_probe10.dll')
ok11 = inject(r'D:\tdsh\wow\tools\lua_probe11.dll')
print('[+] probe10=%s probe11=%s' % (ok10, ok11), flush=True)
time.sleep(2)

mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe10Shm')
if not mf:
    print('[!] probe10 shm missing'); sys.exit(1)
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, SHM10)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

RETDISP = BASE + 0x42c2ca5

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def verify_L(P):
    if not (0x100000000 < P < 0x800000000000): return None
    L = rd(P, 0xe0)
    if len(L) < 0xe0: return None
    top, base_, g, ci = struct.unpack_from('<QQQQ', L, 0x28)
    ok = lambda v: 0x100000000 < v < 0x800000000000
    if not (ok(top) and ok(base_) and ok(g) and ok(ci)): return None
    if not (base_ <= top and top - base_ < 0x400000): return None
    cib = rd(ci, 0x10)
    if len(cib) < 0x10: return None
    func = struct.unpack_from('<Q', cib, 8)[0]
    if not (base_ - 0x3000 <= func <= top + 0x3000): return None
    fb = rd(func, 0x10)
    if len(fb) < 0x10: return None
    return {'L': P, 'top': top, 'base': base_, 'G': g, 'ci': ci, 'func': func, 'func_tt': fb[8]}

print('[*] relocating L (passive, waiting for UI Lua traffic)...', flush=True)
found = None
t_end = time.time() + 1800
n = 0
while time.time() < t_end and not found:
    ctypes.memset(shm + 0x28, 0, 4)
    ctypes.memmove(shm + 0x10, struct.pack('<I', 2), 4)
    t0 = time.time()
    while time.time() - t0 < 8:
        if peek('<I', 0x28) == 2:
            break
        time.sleep(0.01)
    nrec = peek('<I', 0x30)
    n += 1
    for i in range(nrec):
        off = 0x100 + i * REC_SIZE
        slen = peek('<Q', off + 0x18)
        stack = ctypes.string_at(shm + off + 0x20, slen)
        j = stack.find(struct.pack('<Q', RETDISP))
        while j >= 0:
            if j + 0x10 <= len(stack):
                cand = struct.unpack_from('<Q', stack, j + 8)[0]
                v = verify_L(cand)
                if v:
                    found = v
                    break
            j = stack.find(struct.pack('<Q', RETDISP), j + 8)
        if found:
            break
    if n % 60 == 0:
        print('[*] %d rounds...' % n, flush=True)
    time.sleep(0.8)

if not found:
    print('[!] L not found in window'); sys.exit(2)
print('[+] L = %s (G=%s, used=%d)' % (hex(found['L']), hex(found['G']), found['top'] - found['base']), flush=True)
json.dump({k: hex(v) for k, v in found.items()}, open(r'D:\tdsh\wow\tools\l_current.json', 'w'), indent=1)

# set L in probe11
mf11 = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe11Shm')
shm11 = k32.MapViewOfFile(mf11, 0xF001F, 0, 0, 0x100000)
ctypes.memset(shm11 + 0x28, 0, 4)
ctypes.memmove(shm11 + 0x18, struct.pack('<Q', found['L']), 8)
ctypes.memmove(shm11 + 0x10, struct.pack('<I', 6), 4)
time.sleep(0.5)
st = struct.unpack('<I', ctypes.string_at(shm11 + 0x28, 4))[0]
print('[+] probe11 L set, status=%d — READY' % st, flush=True)
print(json.dumps({'pid': pid, 'base': hex(BASE), 'L': hex(found['L'])}), flush=True)
