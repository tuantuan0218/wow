# -*- coding: utf-8 -*-
# arm16.py - inject probe16, resolve hot API closures, arm up to 8 slots, watch.
import ctypes, ctypes.wintypes as wt, struct, json, time, subprocess, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 30436
APIS = [a.encode() for a in (sys.argv[2:] or ['UnitHealth', 'UnitHealthMax', 'GetServerTime', 'GetGameTime'])]
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))

r = subprocess.run(['python', '-u', r'D:\tdsh\wow\tools\inject12.py', str(PID), r'D:\tdsh\wow\tools\lua_probe16.dll'],
                   capture_output=True, text=True)
print(r.stdout, r.stderr)
if 'STEALTH READY' not in r.stdout:
    sys.exit('inject failed')
st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
SHM = int(st12['shm'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0438, False, PID)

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

# search BOTH env tables for each API; collect up to 8 closure slots
NODES = []
env1 = q(int(lc['L'], 16) + 0x90)
if env1:
    NODES.append(('l_gt', q(env1 + 0x28)))
G = int(lc['G'], 16)
reg = q(G + 0xb8)
arr = q(reg + 0x20) if reg else 0
glob = q(arr + 0x18) if arr else 0
if glob:
    NODES.append(('registry', q(glob + 0x28)))

slots = {}  # slot -> api name
for api in APIS:
    for tname, node in NODES:
        if not node:
            continue
        for i in range(1 << 18):
            kval = q(node + i * 48 + 24)
            if not kval or not (0x100000000 < kval < 0x800000000000): continue
            tt = rd(kval + 0x10, 1)
            if not tt or tt[0] != 4: continue
            lnb = rd(kval + 0x18, 8)
            if len(lnb) < 8: continue
            ln = struct.unpack('<Q', lnb)[0]
            if ln != len(api): continue
            s = rd(kval + 0x20, ln + 1)
            if s[:ln] == api:
                closure = q(node + i * 48)
                slots[closure + 0x30] = api.decode()
                break
# extra copies: scan known UnitHealth copies (same orig c.f shared) - skip; env copies suffice
print('[+] slots:', {hex(s): n for s, n in slots.items()})

# fill shm map (entry size 0x40+8*24 = 0x100)
ENTRY = 0x100
nslot = min(len(slots), 8)
for i, (slot, name) in enumerate(list(slots.items())[:8]):
    poke(struct.pack('<Q', slot), 0x400 + i * ENTRY)
poke(struct.pack('<i', nslot), 0x18)
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 3), 0x10)   # arm-multi
st = wait_done()
print('[+] arm-multi status=%d' % st)

# watch
names_l = list(slots.items())[:8]
t0 = time.time()
lasts = [0] * 8
print('[*] watching 120s...')
while time.time() - t0 < 120:
    for i in range(nslot):
        cnt = peek('<I', 0x400 + i * ENTRY + 0x10)
        if cnt != lasts[i]:
            lasts[i] = cnt
            n = peek('<i', 0x400 + i * ENTRY + 0x20)
            vals = []
            for j in range(min(n, 3)):
                v, tt, x = struct.unpack('<QQQ', rd(SHM + 0x400 + i * ENTRY + 0x30 + j * 24, 24))
                f = struct.unpack('<d', struct.pack('<Q', v))[0]
                vals.append('v=%.1f(raw 0x%x) tt=%d' % (f, v, tt))
            print('[%s #%d] ret=%d %s' % (names_l[i][1], cnt, peek('<i', 0x400 + i * ENTRY + 0x18), ' | '.join(vals)), flush=True)
    time.sleep(0.15)
print('[*] done. counts:', lasts)
# disarm
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 4), 0x10)
print('[+] disarm status=%d' % wait_done())
