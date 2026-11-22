# -*- coding: utf-8 -*-
# persistent tap: patch ALL UnitHealth closure copies -> HookFn, watch 40 min.
import ctypes, struct, json, time

PID = 30436
st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
SHM = int(st12['shm'], 16)
HOOK = 0x7ffbddff1440
ORIG = 0x7ff7c7a27b50
SLOTS = [0x571233f790, 0x571263f9e0, 0x571283f870, 0x234abe54680, 0x234abe546b8]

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

# sanity + arm
for s in SLOTS:
    cur = struct.unpack('<Q', rd(s, 8))[0]
    if cur != ORIG:
        print('slot %s unexpected %s, skip' % (hex(s), hex(cur)))
        SLOTS.remove(s)
wr(SHM + 0x58, struct.pack('<Q', ORIG))
for s in SLOTS:
    wr(s, struct.pack('<Q', HOOK))
print('[+] armed %d slots' % len(SLOTS), flush=True)

log = open(r'D:\tdsh\wow\tools\tap_log.txt', 'a')
t0 = time.time()
last = 0
while time.time() - t0 < 2400:
    cnt = struct.unpack('<I', rd(SHM + 0x60, 4))[0]
    if cnt != last:
        n = struct.unpack('<i', rd(SHM + 0x78, 4))[0]
        vals = []
        for i in range(min(n, 3)):
            v, tt, x = struct.unpack('<QQQ', rd(SHM + 0x80 + i * 24, 24))
            f = struct.unpack('<d', struct.pack('<Q', v))[0]
            vals.append('v=%.1f(raw 0x%x) tt=%d x=0x%x' % (f, v, tt, x))
        line = 'tap #%d ret=%d %s' % (cnt, struct.unpack('<i', rd(SHM + 0x68, 4))[0], ' | '.join(vals))
        print(line, flush=True)
        log.write(line + '\n'); log.flush()
        last = cnt
    time.sleep(0.15)
print('[*] window end, total taps:', last)
# stay armed (persistent) - restore only via restore_slots.py
print('[+] hooks left ARMED (persistent)')
