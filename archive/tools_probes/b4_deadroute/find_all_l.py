# -*- coding: utf-8 -*-
# collect DISTINCT lua_States via dispatcher anchor; test each globals table
# for 'print' (the real UI state has stdlib). Picks the UI state, writes l_current.json.
import ctypes, ctypes.wintypes as wt, struct, json, time, sys

PID = 32828
SHM10 = 0x800000
STACK_MAX = 0x3000
REC_SIZE = 0x20 + STACK_MAX

state = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
BASE = int(state['base'], 16)
RETDISP = BASE + 0x42c2ca5

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe10Shm')
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, SHM10)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def verify_L(P):
    if not (0x100000000 < P < 0x800000000000): return None
    Lb = rd(P, 0xe0)
    if len(Lb) < 0xe0: return None
    top, base_, g, ci = struct.unpack_from('<QQQQ', Lb, 0x28)
    ok = lambda v: 0x100000000 < v < 0x800000000000
    if not (ok(top) and ok(base_) and ok(g) and ok(ci)): return None
    if not (base_ <= top and top - base_ < 0x400000): return None
    cib = rd(ci, 0x10)
    if len(cib) < 0x10: return None
    func = struct.unpack_from('<Q', cib, 8)[0]
    if not (base_ - 0x3000 <= func <= top + 0x3000): return None
    fb = rd(func, 0x10)
    if len(fb) < 0x10: return None
    return {'L': P, 'top': top, 'base': base_, 'G': g, 'ci': ci}

def globals_has(G, name_b):
    reg = q(G + 0xb8)
    if not reg: return False
    arr = q(reg + 0x20)
    if not arr: return False
    glob = q(arr + 0x18)
    if not glob: return False
    node = q(glob + 0x28)
    if not node: return False
    for i in range(1 << 17):
        kval = q(node + i * 48 + 24)
        if not kval or not (0x100000000 < kval < 0x800000000000): continue
        tt = rd(kval + 0x10, 1)
        if not tt or tt[0] != 4: continue
        lnb = rd(kval + 0x18, 8)
        if len(lnb) < 8: continue
        ln = struct.unpack('<Q', lnb)[0]
        if ln != len(name_b): continue
        s = rd(kval + 0x20, ln + 1)
        if s[:ln] == name_b:
            return True
    return False

Ls = {}
t_end = time.time() + 240
n = 0
while time.time() < t_end:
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
                if cand not in Ls:
                    v = verify_L(cand)
                    if v:
                        Ls[cand] = v
                        print('[+] distinct L: %s (total %d)' % (hex(cand), len(Ls)), flush=True)
            j = stack.find(struct.pack('<Q', RETDISP), j + 8)
    if len(Ls) >= 6 or (n > 2000 and len(Ls) >= 1):
        break
    time.sleep(0.08)

print('testing globals tables...')
best = None
for cand, v in Ls.items():
    try:
        has_print = globals_has(v['G'], b'print')
        has_uh = globals_has(v['G'], b'UnitHealth')
        has_run = globals_has(v['G'], b'RunScript')
    except Exception as e:
        has_print = has_uh = has_run = False
    print('L=%s G=%s print=%s UnitHealth=%s RunScript=%s' % (hex(cand), hex(v['G']), has_print, has_uh, has_run), flush=True)
    if has_print and has_uh:
        best = v
if not best and Ls:
    best = list(Ls.values())[0]
if best:
    out = {'pid': PID, 'base': hex(BASE), 'L': hex(best['L']), 'G': hex(best['G'])}
    json.dump(out, open(r'D:\tdsh\wow\tools\l_current.json', 'w'), indent=1)
    print('[+] l_current.json updated:', out)
    # set L into probe11
    mf11 = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe11Shm')
    shm11 = k32.MapViewOfFile(mf11, 0xF001F, 0, 0, 0x100000)
    ctypes.memset(shm11 + 0x28, 0, 4)
    ctypes.memmove(shm11 + 0x18, struct.pack('<Q', best['L']), 8)
    ctypes.memmove(shm11 + 0x10, struct.pack('<I', 6), 4)
    time.sleep(0.5)
    print('[+] probe11 L updated')
