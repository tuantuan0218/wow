# -*- coding: utf-8 -*-
# call RunScript via probe11 with a Lua chunk, then read back globals["PBX"].
# usage: python b4_runscript.py "<lua chunk>" [result_global]
import ctypes, ctypes.wintypes as wt, struct, json, time, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 30804
CHUNK = sys.argv[2] if len(sys.argv) > 2 else "PBX=UnitHealth('player')"
RESULT = (sys.argv[3] if len(sys.argv) > 3 else 'PBX').encode()

state = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
L = int(state['L'], 16)
G = int(state['G'], 16)
BASE = int(state['base'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def find_global(name_b):
    reg = q(G + 0xb8)
    arr = q(reg + 0x20)
    glob = q(arr + 0x18)
    node = q(glob + 0x28)
    for i in range(1 << 18):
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

nk, closure, vtt = find_global(b'RunMacro')
print('RunMacro closure=%s tt=%d' % (hex(closure), vtt))
cf = q(closure + 0x30)
print('c.f=%s (rva %s)' % (hex(cf), hex(cf - BASE) if BASE < cf < BASE + 0x44d7000 else '?'))

k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe11Shm')
if not mf:
    sys.exit('probe11 shm missing')
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, 0x100000)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

def poke(data, off):
    ctypes.memmove(shm + off, data, len(data))

def wait_done(timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = peek('<I', 0x28)
        if st in (2, 3):
            return st
        time.sleep(0.01)
    return -1

if len(CHUNK) > 700:
    sys.exit('chunk too long for shm window')
ctypes.memset(shm + 0x28, 0, 4)
poke(struct.pack('<Q', cf), 0x18)
poke(struct.pack('<Q', closure), 0x20)
poke(CHUNK.encode() + b'\0', 0x200)
poke(struct.pack('<Q', 1), 0x24)
poke(struct.pack('<I', 5), 0x10)
st = wait_done()
print('call status=%d ret=%d' % (st, peek('<i', 0x48)))
if st != 2:
    sys.exit(1)

time.sleep(0.3)
r = find_global(RESULT)
if not r:
    print('result global %s not found (chunk may have errored inside pcall)' % RESULT.decode())
    sys.exit(2)
nk2, vval, vtt2 = r
f = struct.unpack('<d', struct.pack('<Q', vval))[0]
extra = q(nk2 + 0x10)
print('globals[%s] = value 0x%x (double %s int %d) tt=%d extra=0x%x' %
      (RESULT.decode(), vval, f, vval if vval < 2**63 else 0, vtt2, extra))
