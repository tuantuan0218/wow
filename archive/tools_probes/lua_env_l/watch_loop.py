# -*- coding: utf-8 -*-
# persistent watcher: capture every ~1.2s, scan stacks for CastSpellByID_C fn
# pointer; on hit extract ctx (L candidate) and verify. Runs up to 40 min.
import ctypes, struct, json, time, sys, ctypes.wintypes as wt

PID = 6008
BASE = 0x7ff7c5a80000
FN = BASE + 0x2cb7bf0
RETDISP = BASE + 0x42c2ca5   # return addr after "call dispatcher(0x42c36c0)"; +8 = saved rcx = L
SHM_SIZE = 0x800000
STACK_MAX = 0x3000
REC_SIZE = 0x20 + STACK_MAX

k32 = ctypes.WinDLL('kernel32')
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe10Shm')
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, SHM_SIZE)
h = k32.OpenProcess(0x0410, False, PID)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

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
    return {'L': hex(P), 'top': hex(top), 'base': hex(base_), 'G': hex(g),
            'ci': hex(ci), 'func': hex(func), 'func_tt': fb[8], 'used': top - base_}

found = []
t_end = time.time() + 2400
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
    hit_this = []
    for i in range(nrec):
        off = 0x100 + i * REC_SIZE
        tid = peek('<I', off)
        rsp = peek('<Q', off + 0x10)
        slen = peek('<Q', off + 0x18)
        stack = ctypes.string_at(shm + off + 0x20, slen)
        j = stack.find(struct.pack('<Q', FN))
        while j >= 0:
            ctx = struct.unpack_from('<Q', stack, j - 8)[0]
            hit_this.append((tid, ctx))
            v = verify_L(ctx)
            print('[hit] tid=%d ctx=%s verify=%s' % (tid, hex(ctx), 'OK' if v else 'no'), flush=True)
            if v:
                found.append(v)
            j = stack.find(struct.pack('<Q', FN), j + 8)
        # dispatcher home-space anchor: [ret 0x42c2ca5][+8]=L(rcx) [+0x10]=rdx [+0x18]=r8
        j = stack.find(struct.pack('<Q', RETDISP))
        while j >= 0:
            if j + 0x20 <= len(stack):
                Lcand = struct.unpack_from('<Q', stack, j + 8)[0]
                v = verify_L(Lcand)
                print('[disp] tid=%d L=%s verify=%s' % (tid, hex(Lcand), 'OK' if v else 'no'), flush=True)
                if v:
                    found.append(v)
            j = stack.find(struct.pack('<Q', RETDISP), j + 8)
    if hit_this:
        json.dump([{'tid': t, 'ctx': hex(c)} for t, c in hit_this],
                  open(r'D:\tdsh\wow\tools\watch_hits.json', 'w'))
    if n % 30 == 0:
        print('[watch] %d rounds, still waiting...' % n, flush=True)
    time.sleep(1.0)

json.dump(found, open(r'D:\tdsh\wow\tools\l_final.json', 'w'), indent=1)
print('DONE. verified L:', json.dumps(found, indent=1))
