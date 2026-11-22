# -*- coding: utf-8 -*-
# probe12_call.py - drive probe12 (address-based shm) to call a global API by name.
# usage: python probe12_call.py <ApiName> "<string arg>" [ResultGlobal]
import ctypes, ctypes.wintypes as wt, struct, json, time, sys

API = sys.argv[1].encode() if len(sys.argv) > 1 else b'RunMacro'
ARG = sys.argv[2] if len(sys.argv) > 2 else "/run PBX=1+1"
RESULT = (sys.argv[3] if len(sys.argv) > 3 else 'PBX').encode()

st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
PID = st12['pid']
SHM = int(st12['shm'], 16)
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
L = int(lc['L'], 16)
G = int(lc['G'], 16)
BASE = int(lc['base'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0438, False, PID)  # VM_READ|VM_WRITE|VM_OP|QUERY

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def wr(va, data):
    got = ctypes.c_size_t(0)
    k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), ctypes.byref(got))
    return got.value == len(data)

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

print('hb=%d' % peek('<I', 8))
# set L (cmd6)
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', L), 0x18)
poke(struct.pack('<I', 6), 0x10)
print('set L status=%d' % wait_done())

def find_global(node, name_b):
    for i in range(1 << 17):
        nk = node + i * 48
        kval = q(nk + 24)
        if not kval or not (0x100000000 < kval < 0x800000000000):
            continue
        tt = rd(kval + 0x10, 1)
        if not tt or tt[0] != 4:
            continue
        lnb = rd(kval + 0x18, 8)
        if len(lnb) < 8:
            continue
        ln = struct.unpack('<Q', lnb)[0]
        if ln != len(name_b):
            continue
        s = rd(kval + 0x20, ln + 1)
        if s[:ln] == name_b:
            return nk, q(nk), q(nk + 8) & 0xff
    return None

reg = q(G + 0xb8)
arr = q(reg + 0x20)
glob = q(arr + 0x18)
gnode = q(glob + 0x28)
r = find_global(gnode, API)
if not r:
    sys.exit('%s not in globals of L=%s' % (API.decode(), hex(L)))
nk, closure, vtt = r
cf = q(closure + 0x30)
print('%s closure=%s c.f=%s (rva %s)' % (API.decode(), hex(closure), hex(cf),
      hex(cf - BASE) if BASE < cf < BASE + 0x44d7000 else '?'))

poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', cf), 0x18)
poke(struct.pack('<Q', closure), 0x20)
poke(ARG.encode() + b'\0', 0x200)
poke(struct.pack('<Q', 1), 0x24)
poke(struct.pack('<I', 5), 0x10)
st = wait_done()
print('call status=%d ret=%d' % (st, peek('<i', 0x48)))
if st != 2:
    sys.exit(1)
time.sleep(0.3)
if RESULT:
    # refresh globals pointers (table may rehash)
    reg = q(G + 0xb8); arr = q(reg + 0x20); glob = q(arr + 0x18); gnode = q(glob + 0x28)
    r2 = find_global(gnode, RESULT)
    if not r2:
        print('result global %s missing' % RESULT.decode())
        sys.exit(2)
    nk2, vval, vtt2 = r2
    f = struct.unpack('<d', struct.pack('<Q', vval))[0]
    extra = q(nk2 + 0x10)
    print('globals[%s] = 0x%x (double %s) tt=%d extra=0x%x' % (RESULT.decode(), vval, f, vtt2, extra))
