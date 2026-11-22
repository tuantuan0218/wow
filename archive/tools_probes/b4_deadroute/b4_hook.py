# -*- coding: utf-8 -*-
# b4_hook.py - arm the parasite hook on a hot API closure, then issue a call.
# usage: python b4_hook.py <pid> <HookApiName> <TargetApiName> <string arg>
import ctypes, ctypes.wintypes as wt, struct, json, time, sys

PID = int(sys.argv[1])
HOOK_API = sys.argv[2].encode() if len(sys.argv) > 2 else b'GetTime'
TARGET_API = sys.argv[3].encode() if len(sys.argv) > 3 else b'UnitHealth'
ARG = sys.argv[4] if len(sys.argv) > 4 else 'player'

st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
SHM = int(st12['shm'], 16)
BASE_DLL = int(st12['base_dll'], 16)
HOOK_RVA = int(st12['hook_rva'], 16)
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
L = int(lc['L'], 16)
BASE = int(lc['base'], 16)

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

# locate api env table from l_current (api_env == l_gt table for this VM)
env = int(lc.get('lgt'), 16) if lc.get('lgt') else None
if not env:
    # fallback: l_gt at L+0x90
    env = q(L + 0x90)
node = q(env + 0x28)
print('[*] api env=%s node=%s' % (hex(env), hex(node)))

rh = find_in_table(node, HOOK_API)
rt = find_in_table(node, TARGET_API)
if not rh or not rt:
    sys.exit('hook/target api not found: hook=%s target=%s' % (bool(rh), bool(rt)))
nk_h, closure_h, _ = rh
nk_t, closure_t, _ = rt
cf_t = q(closure_t + 0x30)
print('[+] hook %s closure=%s  target %s closure=%s c.f=%s (rva %s)' %
      (HOOK_API.decode(), hex(closure_h), TARGET_API.decode(), hex(closure_t), hex(cf_t),
       hex(cf_t - BASE) if BASE < cf_t < BASE + 0x44d7000 else '?'))

# set L
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', L), 0x18)
poke(struct.pack('<I', 6), 0x10)
assert wait_done() == 2, 'set L failed'
print('[+] L set')

# arm: patch hook closure's c.f slot
slot = closure_h + 0x30
orig = q(slot)
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', slot), 0x2C)
poke(struct.pack('<Q', orig), 0x58)   # pre-seed orig (executor will read slot anyway)
poke(struct.pack('<I', 1), 0x10)
st = wait_done()
print('[+] arm status=%d (orig c.f=%s, hook=%s)' % (st, hex(orig), hex(BASE_DLL + HOOK_RVA)))
assert st == 2, 'arm failed'

# verify hook heartbeats
hb0 = peek('<I', 0x0C)
time.sleep(2)
hb1 = peek('<I', 0x0C)
print('[+] hook hb %d -> %d (VM is calling us: %s)' % (hb0, hb1, hb1 > hb0))

# issue the target call
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', cf_t), 0x18)
poke(struct.pack('<Q', closure_t), 0x20)
poke(struct.pack('<Q', 1), 0x24)
poke(ARG.encode() + b'\0', 0x200)
poke(struct.pack('<I', 5), 0x10)
st = wait_done(15)
print('[+] call status=%d ret=%d' % (st, peek('<i', 0x50)))
if st == 2:
    rv, rt2, rx = peek('<Q', 0x38), peek('<Q', 0x40), peek('<Q', 0x48)
    f = struct.unpack('<d', struct.pack('<Q', rv))[0]
    print('[RESULT] %s(%s) = %.1f (raw 0x%x) tt=%d extra=0x%x' %
          (TARGET_API.decode(), ARG, f, rv, rt2, rx))
    json.dump({'api': TARGET_API.decode(), 'arg': ARG, 'value_raw': rv, 'value_double': f,
               'tt': rt2, 'extra': rx}, open(r'D:\tdsh\wow\tools\b4_result.json', 'w'))

# disarm
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 2), 0x10)
print('[+] disarm status=%d' % wait_done())
