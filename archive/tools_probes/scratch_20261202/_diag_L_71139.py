# -*- coding: utf-8 -*-
# 诊断：71139 上老 L 锚槽现状 + .data 结构化扫 L 候选（tt=8 lua_State 特征）
import ctypes, ctypes.wintypes as wt, struct, sys

PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'

class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 1024)(); need = wt.DWORD(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MODULEINFO()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(MODULEINFO))
BASE = mi.lpBaseOfDll

def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    b = rd(va, 8)
    return struct.unpack('<Q', b)[0] if len(b) == 8 else 0

print(f'BASE={BASE:#x}')
# ① 老锚槽现状
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    v = q(BASE + rva)
    print(f'锚 .data+{rva:#x} = {v:#x}')

# ② 判定一个候选是否 lua_State：tt=8 @+0x10, top/base/g/ci 结构自洽
import time
DEADLINE = time.time() + 60

def is_L(v):
    if not (0x100000000 < v < 0x800000000000):
        return False
    if time.time() > DEADLINE:
        raise TimeoutError
    tt4 = rd(v + 0x10, 1)
    if not tt4 or tt4[0] != 8:
        return False
    head = rd(v, 0x48)
    if len(head) < 0x48:
        return False
    tt = head[0x10]
    top, base, g, ci = struct.unpack_from('<QQQQ', head, 0x28)  # top@+0x28 base@+0x30 g@+0x38 ci@+0x40
    if tt != 8:
        return False
    if not (0x100000000 < g < 0x800000000000):
        return False
    # g 指回堆，且 g 的 registry(TValue) 指针也应像堆
    reg = q(g + 0xb8)
    return 0x100000000 < reg < 0x800000000000 and (top & 7) == 0 and (base & 7) == 0

# ③ .data 结构化扫（VA 0x5c9e000..0x8506761，8 字节步进，两遍采样窗口限速）
DATA_LO, DATA_HI = 0x5c9e000, 0x8506761
CH = 8 * 1024 * 1024
cands = []
for off in range(DATA_LO, DATA_HI, CH):
    blk = rd(BASE + off, min(CH, DATA_HI - off))
    if not blk:
        continue
    for i in range(0, len(blk) - 8, 8):
        v = struct.unpack_from('<Q', blk, i)[0]
        if 0x100000000 < v < 0x800000000000:
            if is_L(v):
                cands.append((off + i, v))
                print(f'[L候选] .data+{off+i:#x} -> L={v:#x}')
                if len(cands) >= 8:
                    break
    if len(cands) >= 8:
        break
print(f'候选总数（本窗口截断到 8）: {len(cands)}')
