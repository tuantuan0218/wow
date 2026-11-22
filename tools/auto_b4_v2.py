# -*- coding: utf-8 -*-
# auto_b4_v2.py - safe architecture bootstrap:
#  wait game -> stealth inject probe12 -> find UI VM (G/L) -> RunScript("PBX=...")
#  -> read PBX from API env + l_gt -> report
import ctypes, ctypes.wintypes as wt, struct, json, time, subprocess, sys

SCRIPT = sys.argv[1] if len(sys.argv) > 1 else "PBX=UnitHealth('player')"
RESULT = (sys.argv[2] if len(sys.argv) > 2 else 'PBX').encode()
SHM_SIZE = 0x100000

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]

def log(*a):
    print(*a, flush=True)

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
    return max(procs, key=lambda x: x['WorkingSet64'])['Id'] if procs else None

log('[*] waiting for game (WS>1.5GB)...')
pid = None
while not pid:
    pid = find_game()
    time.sleep(5)
log('[+] pid', pid)

h = k32.OpenProcess(0x0438, False, pid)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def wr(va, data):
    got = ctypes.c_size_t(0)
    return k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), ctypes.byref(got))

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def get_base():
    hmod = wt.HMODULE(); need = wt.DWORD(0)
    psapi.EnumProcessModules(ctypes.c_void_p(h), ctypes.byref(hmod), ctypes.sizeof(hmod), ctypes.byref(need))
    return hmod.value

BASE = get_base()
log('[+] base', hex(BASE))

# --- stealth inject probe12 ---
r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject12.py', str(pid), r'D:\tdsh\wow\tools\lua_probe12b.dll'],
                   capture_output=True, text=True)
log(r.stdout)
if 'STEALTH READY' not in r.stdout:
    sys.exit('inject failed')
st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
SHM = int(st12['shm'], 16)

def peek(fmt, off):
    return struct.unpack_from(fmt, rd(SHM + off, struct.calcsize(fmt)))[0]

def poke(data, off):
    wr(SHM + off, data)

def wait_done(timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = peek('<I', 0x28)
        if st in (2, 3):
            return st
        time.sleep(0.01)
    return -1

# --- find VM (registry signature) ---
sys.path.insert(0, r'D:\tdsh\wow\tools')
log('[*] locating VM...')
vm = None
t_end = time.time() + 600
while time.time() < t_end and not vm:
    # inline simplified find_vms: scan for G signature
    class MBI(ctypes.Structure):
        _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                    ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                    ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    mbi = MBI()
    regions = []
    addr = 0
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08):
            regions.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    import numpy as np
    CHUNK = 16 * 1024 * 1024
    for base, size in regions:
        off = 0
        while off < size and not vm:
            n = min(CHUNK, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            cnt = (len(data) // 8) * 8
            arr = np.frombuffer(data[:cnt], dtype='<u8')
            idx = np.nonzero(arr == 5)[0]
            for k in idx:
                if k == 0: continue
                v = int(arr[k - 1])
                if not (0x100000000 < v < 0x800000000000): continue
                Gcand = base + off + int(k) * 8 - 8 - 0xb8
                if Gcand <= 0: continue
                tt = rd(v + 0x10, 1)
                if not tt or tt[0] != 5: continue
                Lc = Gcand - 0xe8
                Lb = rd(Lc, 0xe0)
                if len(Lb) < 0xe0: continue
                top, base_, g2, ci = struct.unpack_from('<QQQQ', Lb, 0x28)
                if g2 != Gcand: continue
                ok = lambda x: 0x100000000 < x < 0x800000000000
                if not (ok(top) and ok(base_) and ok(ci)): continue
                if not (base_ <= top and top - base_ < 0x200000): continue
                # globals via l_gt TValue at L+0x90
                lgt = q(Lc + 0x90)
                if not (0x100000000 < lgt < 0x800000000000): continue
                vm = {'G': Gcand, 'L': Lc, 'lgt': lgt}
                break
            off += n
    if not vm:
        time.sleep(5)
log('[+] VM: L=%s G=%s l_gt=%s' % (hex(vm['L']), hex(vm['G']), hex(vm['lgt'])))
json.dump({'pid': pid, 'base': hex(BASE), 'L': hex(vm['L']), 'G': hex(vm['G']), 'lgt': hex(vm['lgt'])},
          open(r'D:\tdsh\wow\tools\l_current.json', 'w'), indent=1)

# --- find API env table: scan closures grouped by env (reuse quick single-pass) ---
log('[*] locating API env table...')
regions2 = regions
api_env = None
import collections
envcount = collections.Counter()
for base, size in regions2:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        u8 = np.frombuffer(data[:cnt], dtype='u1')
        cand = np.nonzero(u8[0x10::8] == 6)[0]
        limit = len(arr) - 7
        for k in cand:
            if k >= limit: continue
            cf = int(arr[k + 6])
            if not (BASE + 0x1000 <= cf <= BASE + 0x44d7000): continue
            envcount[int(arr[k + 4])] += 1
        off += n
for env, cnt2 in envcount.most_common(5):
    tt = rd(env + 0x10, 1) if 0x100000000 < env < 0x800000000000 else None
    if tt and tt[0] == 5 and cnt2 > 1000:
        api_env = env
        break
log('[+] api env table = %s' % (hex(api_env) if api_env else 'NOT FOUND'))

def find_in_table(node, name_b, cap=1 << 18):
    for i in range(cap):
        nk = node + i * 48
        kval = q(nk + 24)
        if not kval or not (0x100000000 < kval < 0x800000000000): continue
        tt = rd(kval + 0x10, 1)
        if not tt or tt[0] != 4: continue
        lnb = rd(kval + 0x18, 8)
        if len(lnb) < 8: continue
        ln = struct.unpack('<Q', lnb)[0]
        if ln != len(name_b): continue
        s = rd(kval + 0x20, ln + 1)
        if s[:ln] == name_b:
            return nk, q(nk), q(nk + 8) & 0xff
    return None

r = None
for attempt in range(60):
    node = q(api_env + 0x28)
    r = find_in_table(node, b'RunScript')
    if r:
        break
    log('[*] RunScript not yet present, retry %d/60 (waiting world load)...' % (attempt + 1))
    time.sleep(10)
if not r:
    sys.exit('RunScript never appeared')
log('[+] RunScript:', (hex(r[1]), 'cf=' + hex(q(r[1] + 0x30))))
nk, closure, vtt = r
cf = q(closure + 0x30)

# --- set L, call RunScript(CHUNK) ---
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', vm['L']), 0x18)
poke(struct.pack('<I', 6), 0x10)
assert wait_done() == 2, 'set L failed'
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', cf), 0x18)
poke(struct.pack('<Q', closure), 0x20)
poke(SCRIPT.encode() + b'\0', 0x200)
poke(struct.pack('<Q', 1), 0x24)
poke(struct.pack('<I', 5), 0x10)
st = wait_done(15)
log('[+] RunScript status=%d ret=%d' % (st, peek('<i', 0x48)))

# --- read PBX from api env and l_gt ---
time.sleep(0.3)
for tbl_name, node in (('api_env', q(api_env + 0x28)), ('l_gt', q(vm['lgt'] + 0x28))):
    if not node: continue
    r2 = find_in_table(node, RESULT)
    if r2:
        nk2, vval, vtt2 = r2
        f = struct.unpack('<d', struct.pack('<Q', vval))[0]
        log('[RESULT] %s[%s] = 0x%x (double %s) tt=%d extra=0x%x' %
            (tbl_name, RESULT.decode(), vval, f, vtt2, q(nk2 + 0x10)))

