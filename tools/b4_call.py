# -*- coding: utf-8 -*-
# resolve API closure from live globals (by name), then call it via probe11.
import ctypes, ctypes.wintypes as wt, struct, json, time, sys

PID = 30804
BASE = 0x7ff7c5a80000
L = 0x21720bf6228
G = 0x21720bf6310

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

# registry -> globals
reg = q(G + 0xb8)
arr = q(reg + 0x20)
glob = q(arr + 0x18)
node = q(glob + 0x28)
print('registry=%s globals=%s node=%s' % (hex(reg), hex(glob), hex(node)))

def find_api(name_b):
    for i in range(1 << 16):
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
            vval = q(nk)        # Node = {val(24)|key(24)}
            vtt = q(nk + 8) & 0xff
            return nk, vval, vtt
    return None

for api in (b'UnitHealth', b'UnitHealthMax', b'UnitPower', b'UnitPowerMax'):
    r = find_api(api)
    if not r:
        print(api, 'NOT FOUND'); continue
    nk, vval, vtt = r
    cf = q(vval + 0x30) if 0x100000000 < vval < 0x800000000000 else 0
    print('%s: node=%s closure=%s tt=%d c.f=%s (rva %s)' %
          (api.decode(), hex(nk), hex(vval), vtt, hex(cf),
           hex(cf - BASE) if BASE < cf < BASE + 0x44d7000 else '?'))

# --- call UnitHealth("player") via probe11 ---
api = find_api(b'UnitHealth')
if not api:
    sys.exit('no UnitHealth')
nk, closure, vtt = api
cf = q(closure + 0x30)

k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe11Shm')
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, 0x100000)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

def poke(data, off):
    ctypes.memmove(shm + off, data, len(data))

def wait_done(timeout=8):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = peek('<I', 0x28)
        if st in (2, 3):
            return st
        time.sleep(0.01)
    return -1

# L already set by auto_b4; verify heartbeat
print('probe11 hb=%d' % peek('<I', 8))
ctypes.memset(shm + 0x28, 0, 4)
poke(struct.pack('<Q', cf), 0x18)
poke(struct.pack('<Q', closure), 0x20)
poke(b'player\0', 0x200)
poke(struct.pack('<Q', 1), 0x24)
poke(struct.pack('<I', 5), 0x10)
st = wait_done()
print('call status=%d' % st)
if st == 2:
    rv, rt, rx = peek('<Q', 0x30), peek('<Q', 0x38), peek('<Q', 0x40)
    ret = peek('<i', 0x48)
    f = struct.unpack('<d', struct.pack('<Q', rv))[0]
    print('UnitHealth("player") = value 0x%x (double %s, int %d) tt=%d extra=0x%x ret=%d' %
          (rv, f, rv & 0x7fffffffffffffff, rt, rx, ret))
