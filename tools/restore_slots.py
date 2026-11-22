# -*- coding: utf-8 -*-
# restore_slots.py - disarm all UnitHealth hooks (restore orig c.f)
import ctypes, struct

PID = 30436
ORIG = 0x7ff7c7a27b50
SLOTS = [0x571233f790, 0x571263f9e0, 0x571283f870, 0x234abe54680, 0x234abe546b8]

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0438, False, PID)

def wr(va, data):
    got = ctypes.c_size_t(0)
    return k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), ctypes.byref(got))

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

for s in SLOTS:
    cur = struct.unpack('<Q', rd(s, 8))[0]
    wr(s, struct.pack('<Q', ORIG))
    print('slot %s: %s -> %s' % (hex(s), hex(cur), hex(ORIG)))
print('all restored')
