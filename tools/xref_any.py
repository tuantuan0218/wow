# -*- coding: utf-8 -*-
# xref_any.py — 任意 rel32 引用 + 全内存绝对指针引用
# 用法：python xref_any.py <pid> <rva_hex>
import ctypes, struct, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]); TARGET = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll
BASE = module_base()
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

# 1. .text 内任意 rel32（p+4+val == TARGET）
rels = []
for off in range(0x1000, 0x44d72ec, 0x1000000):
    chunk = rd(BASE + off, min(0x1000000, 0x44d72ec - off))
    if not chunk:
        continue
    arr = np.frombuffer(chunk[:len(chunk) - 4], dtype=np.uint8)
    for i in np.nonzero(arr == (TARGET & 0xff))[0]:
        if i + 4 >= len(chunk):
            continue
        rel = struct.unpack_from('<i', chunk, i)[0]
        if off + i + 4 + rel == TARGET:
            rels.append(off + i)
print(f'rel32 引用点 ({len(rels)}):')
for a in rels:
    print(f'  {a:#x}')

# 2. 全内存扫绝对指针 BASE+TARGET
import ctypes.wintypes as wt
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
target_q = BASE + TARGET
pat = struct.pack('<Q', target_q)
addr = 0; mbi = MBI()
found = []
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    b = mbi.BaseAddress or 0
    if mbi.State == 0x1000 and mbi.Protect not in (0x104, 0x1, 0, 0x100):  # 跳 PAGE_NOACCESS/GUARD
        sz = mbi.RegionSize
        off2 = 0
        while off2 < sz:
            d = rd(b + off2, min(0x1000000, sz - off2))
            if not d:
                break
            i = d.find(pat)
            while i != -1:
                found.append(b + off2 + i)
                i = d.find(pat, i + 1)
            off2 += len(d)
    addr = b + max(mbi.RegionSize, 0x1000)
print(f'绝对指针命中 ({len(found)}):')
for a in found:
    print(f'  {a:#x}')
