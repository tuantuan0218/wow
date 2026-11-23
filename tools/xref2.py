# -*- coding: utf-8 -*-
# xref2.py — 带反汇编验证的 e8 rel32 xref（回溯验证消除假阳性）
# 用法：python xref2.py <pid> <target_rva_hex>
import ctypes, struct, sys, json
import numpy as np
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
TARGET = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()
print(f'BASE={BASE:#x}, target={TARGET:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

# 1. 找所有字节级 e8 候选
lo, hi = 0x1000, 0x44d72ec
CH = 16 * 1024 * 1024
cands = []
off = lo
while off < hi:
    n = min(CH + 8, hi - off)
    chunk = rd(BASE + off, n)
    if chunk:
        arr = np.frombuffer(chunk[:len(chunk) - 5], dtype=np.uint8)
        m = np.nonzero(arr == 0xe8)[0]
        for i in m:
            rel = struct.unpack_from('<i', chunk, i + 1)[0]
            if off + i + 5 + rel == TARGET:
                cands.append(int(off + i))
    off += CH
print(f'字节级候选 = {len(cands)}')

# 2. 回溯验证：candidate-k (k=0..40) 开始线性反汇编，看是否恰好落在 candidate 上是 call
verified = []
for c in cands:
    for k in range(0, 41):
        start = c - k
        if start < lo:
            break
        code = rd(BASE + start, k + 8)
        if not code:
            break
        hit = False
        for ins in md.disasm(code, start):
            if ins.address == c:
                if ins.mnemonic == 'call' and ins.op_str.startswith('0x'):
                    hit = True
                break
            if ins.address > c:
                break
        if hit:
            verified.append((c, k))
            break
print(f'验证后调用点 = {len(verified)}')
for c, k in verified:
    print(f'  {c:#x} (回溯 {k})')
json.dump({'target': hex(TARGET), 'callers': [hex(c) for c, _ in verified]},
          open(r'D:\tdsh\wow\tools\xref2_result.json', 'w'), indent=1)
