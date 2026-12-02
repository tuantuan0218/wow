# -*- coding: utf-8 -*-
# _layout_probe8.py — 只读终验3：[L+0xe0] 对象 vs 令牌守卫解混淆值
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
k32 = ctypes.WinDLL('kernel32', use_last_error=True); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, n):
    b = ctypes.create_string_buffer(n); g = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n, ctypes.byref(g)): return b.raw[:g.value]
    return b''
def q(va, o=0):
    d = rd(va + o, 8); return struct.unpack('<Q', d)[0] if len(d) == 8 else None
def b1(va, o=0):
    d = rd(va + o, 1); return d[0] if d else None
def isptr(v): return v is not None and 0x100000000 < v < 0x800000000000
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    L = q(BASE + rva)
    if isptr(L) and isptr(q(L, 0x90)) and b1(q(L, 0x90), 0x10) == 5: break
pe = q(L, 0xe0)
print(f'L={L:#x}  [L+0xe0]={pe:#x}  L-[L+0xe0]=0x{L-pe:x}')
tok = q(L, 0x18)
print(f'[L+0x18] (加密令牌, 0x42c2630: add rcx,0x18) = {tok:#016x}')
b = struct.unpack('<8B', struct.pack('<Q', tok))
deob = bytes([b[1] ^ 0x9d, b[0] ^ 0xa2, b[3] ^ 0x7f, b[2] ^ 0x55,
              b[5] ^ 0xea, b[7] ^ 0x8a, b[6] ^ 0xf1, b[4] ^ 0x32])
deobv = struct.unpack('<Q', deob)[0]
print(f'解混淆后 = {deobv:#018x}   ({deob.hex()})')
print(f'[pe+0x00] = {q(pe,0) if isptr(pe) else None:#018x}   == 解混淆值 ? {isptr(pe) and q(pe,0) == deobv}')
print(f'[pe+0x08] = {q(pe,8) if isptr(pe) else 0:#018x}')
print(f'[pe+0x10] = {q(pe,0x10) if isptr(pe) else 0:#018x}')
print(f'[pe+0x18] = {q(pe,0x18) if isptr(pe) else 0:#018x}')
print(f'[pe+0xef2] = {b1(pe,0xef2) if isptr(pe) else None}')
print(f'pe 可读范围探测: read 0x1000 head? {len(rd(pe, 0x100))==0x100}')
print(f'  若 pe 当 ci: ci->base=[pe+0]={q(pe,0):#x} ci->func=[pe+8]={q(pe,8):#x} → 合法 TValue*? {isptr(q(pe,8))}')
print(f'  q(L+0x40)={q(L,0x40):#x}  == pe ? {q(L,0x40) == pe}')
print('\n  L+0x00..0x110 关键槽复述:')
for o in (0x10, 0x18, 0x28, 0x30, 0x38, 0x40, 0x50, 0x58, 0x60, 0x68, 0x70, 0x74, 0x78, 0x88, 0x90, 0xd0, 0xe0):
    print(f'    L+0x{o:03x} = {q(L,o):#018x}')
