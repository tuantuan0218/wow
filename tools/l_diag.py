# -*- coding: utf-8 -*-
# l_diag.py — 诊断两个 mainthread L：ci 链深度/运行帧/栈状态
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = 35460
LS = [0x21ea15a52c8, 0x21f076e2398]
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

for L in LS:
    print(f'=== L = {L:#x} ===')
    print(f'  top={q(L+0x28):#x} base={q(L+0x30):#x} g={q(L+0x38):#x} ci={q(L+0x40):#x}')
    ci = q(L + 0x40)
    # 走 ci 链：标准 Lua5.1 ci 含 prev/next；这里试 +0x8 func +0x10 prev？
    # 先 dump ci 附近
    for off in range(0, 0xE8, 8):
        v = q(L + off)
        print(f'  L+{off:#04x} = {v:#x}')
    # ci dump
    print(f'  --- ci {ci:#x} ---')
    for off in range(0, 0x80, 8):
        print(f'  ci+{off:#04x} = {q(ci+off):#x}')
