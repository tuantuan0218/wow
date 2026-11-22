# -*- coding: utf-8 -*-
# pb_stream.py - pixelbridge data layer: stream tapped values to JSON for PBRotate.
# watches probe14 shm (tap counters) and writes D:\tdsh\wow\tools\pb_data.json atomically.
import ctypes, struct, json, time, os

st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
PID = st12['pid']
SHM = int(st12['shm'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

OUT = r'D:\tdsh\wow\tools\pb_data.json'
last = -1
t0 = time.time()
print('[*] pb_stream: watching taps ->', OUT, flush=True)
while time.time() - t0 < 1800:
    cnt = struct.unpack('<I', rd(SHM + 0x60, 4))[0]
    n = struct.unpack('<i', rd(SHM + 0x78, 4))[0]
    if cnt != last and n > 0:
        last = cnt
        vals = []
        for i in range(min(n, 4)):
            v, tt, x = struct.unpack('<QQQ', rd(SHM + 0x80 + i * 24, 24))
            f = struct.unpack('<d', struct.pack('<Q', v))[0]
            vals.append({'raw': v, 'double': f, 'tt': tt, 'extra': x})
        payload = {'ts': time.time(), 'tap': cnt, 'ret': struct.unpack('<i', rd(SHM + 0x68, 4))[0],
                   'hp': vals[0] if vals else None, 'values': vals}
        tmp = OUT + '.tmp'
        json.dump(payload, open(tmp, 'w'))
        os.replace(tmp, OUT)
        print('[+]', json.dumps(payload), flush=True)
    time.sleep(0.25)
print('[*] pb_stream end')
