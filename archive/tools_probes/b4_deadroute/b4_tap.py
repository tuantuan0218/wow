# -*- coding: utf-8 -*-
# b4_tap.py - arm probe14 tap on UnitHealth closure; watch the harvested stream.
import ctypes, ctypes.wintypes as wt, struct, json, time, subprocess, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 30436
TAP_API = (sys.argv[2] if len(sys.argv) > 2 else 'UnitHealth').encode()
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0

lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
BASE = int(lc['base'], 16)

# 1) inject probe14
r = subprocess.run(['python', '-u', r'D:\tdsh\wow\tools\inject12.py', str(PID), r'D:\tdsh\wow\tools\lua_probe14.dll'],
                   capture_output=True, text=True)
print(r.stdout, r.stderr)
assert 'STEALTH READY' in r.stdout
st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
SHM = int(st12['shm'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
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

# 2) find tap closure in api env
env = int(lc['lgt'], 16) if lc.get('lgt') else q(int(lc['L'], 16) + 0x90)
node = q(env + 0x28)
closure = None
for i in range(1 << 18):
    kval = q(node + i * 48 + 24)
    if not kval or not (0x100000000 < kval < 0x800000000000): continue
    tt = rd(kval + 0x10, 1)
    if not tt or tt[0] != 4: continue
    lnb = rd(kval + 0x18, 8)
    if len(lnb) < 8: continue
    ln = struct.unpack('<Q', lnb)[0]
    if ln != len(TAP_API): continue
    s = rd(kval + 0x20, ln + 1)
    if s[:ln] == TAP_API:
        closure = q(node + i * 48)
        break
assert closure, 'api not found'
print('[+] %s closure=%s orig c.f=%s' % (TAP_API.decode(), hex(closure), hex(q(closure + 0x30))))

# 3) arm
slot = closure + 0x30
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', slot), 0x2C)
poke(struct.pack('<I', 1), 0x10)
st = wait_done()
print('[+] arm status=%d orig=%s' % (st, hex(peek('<Q', 0x58))))
assert st == 2

# 4) watch stream
t0 = time.time()
last = -1
seen = 0
while time.time() - t0 < DUR:
    n = peek('<i', 0x78)
    cnt = peek('<I', 0x60)
    if cnt != last:
        last = cnt
        vals = []
        for i in range(min(n, 4)):
            v = peek('<Q', 0x80 + i * 24)
            tt = peek('<Q', 0x80 + i * 24 + 8)
            x = peek('<Q', 0x80 + i * 24 + 0x10)
            f = struct.unpack('<d', struct.pack('<Q', v))[0]
            vals.append('v=%s(%.1f) tt=%d x=0x%x' % (hex(v), f, tt, x))
        print('tap #%d ret=%d: %s' % (cnt, peek('<i', 0x68), ' | '.join(vals)), flush=True)
        seen += 1
    time.sleep(0.2)
print('[+] taps seen:', seen)

# 5) disarm
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 2), 0x10)
print('[+] disarm status=%d' % wait_done())
