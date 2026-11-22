# -*- coding: utf-8 -*-
# extract L from raw stack dumps: find fn ptr (BASE+0x2cb7bf0 = CastSpellByID_C)
# on VM thread stack; the qword right before it = ctx passed to the C fn = L.
import struct, json, sys, ctypes, ctypes.wintypes as wt

PID = 6008
BASE = 0x7ff7c5a80000
FN = BASE + 0x2cb7bf0

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def verify_L(P, depth=0):
    L = rd(P, 0xe0)
    if len(L) < 0xe0: return None
    top, base_, g, ci = struct.unpack_from('<QQQQ', L, 0x28)
    ok_ptr = lambda v: 0x100000000 < v < 0x800000000000
    if not (ok_ptr(top) and ok_ptr(base_) and ok_ptr(g) and ok_ptr(ci)): return None
    if not (base_ <= top and top - base_ < 0x400000): return None
    cib = rd(ci, 0x10)
    if len(cib) < 0x10: return None
    func = struct.unpack_from('<Q', cib, 8)[0]
    if not (base_ - 0x3000 <= func <= top + 0x3000): return None
    fb = rd(func, 0x10)
    if len(fb) < 0x10: return None
    return {'L': hex(P), 'top': hex(top), 'base': hex(base_), 'G': hex(g),
            'ci': hex(ci), 'func': hex(func), 'func_tt': fb[8],
            'used': top - base_}

files = sys.argv[1:]
results = []
for f in files:
    j = json.load(open(f))
    for rec in j['records']:
        stack = bytes.fromhex(rec['stack'])
        rsp = int(rec['rsp'], 16)
        i = 0
        while True:
            i = stack.find(struct.pack('<Q', FN), i)
            if i < 0: break
            ctx = struct.unpack_from('<Q', stack, i - 8)[0]
            arg2 = struct.unpack_from('<Q', stack, i + 8)[0]
            print('tid=%d stack_slot=rsp%+d ctx=%s arg2=%s' %
                  (rec['tid'], i - 0x1000, hex(ctx), hex(arg2)))
            v = verify_L(ctx)
            if v:
                print('  >>> L VERIFIED:', json.dumps(v))
                results.append(v)
            else:
                print('  ctx fails L-verify (maybe wrapper); peek:', rd(ctx, 0x40).hex() if ctx > 0x10000 else 'n/a')
            i += 8
json.dump(results, open(r'D:\tdsh\wow\tools\l_fromstack.json', 'w'), indent=1)
print('verified L count:', len(results))
