# -*- coding: utf-8 -*-
# _disasm_probe3.py — 修正 callee RVA（addr - BASE）并定位 0x6965e0 真尾声
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.syntax = capstone.CS_OPT_SYNTAX_INTEL

def show(va, n=40, maxb=400, label=''):
    ins = []
    for i in md.disasm(rd(va, maxb), va):
        ins.append((i.address, i.mnemonic, i.op_str))
        if len(ins) >= n: break
    for a, m, o in ins:
        print('     +0x%03x  %-22s %s%s' % (a - va, m, o, '  <== RET' if m.startswith('ret') else ''))
    return ins

print('BASE=0x%x' % BASE)
print('\n== callee 身份（RVA = 绝对地址 - BASE）==')
calees = [0x7ff7c41e01c0, 0x7ff7c41df620, 0x7ff7c41e11c0, 0x7ff7c41e03b0,
          0x7ff7c41df4f0, 0x7ff7c2ba3150, 0x7ff7c41df0d0, 0x7ff7c41e1d70,
          0x7ff7c41e0630, 0x7ff7c2133dc0, 0x7ff7c41e11c0]
for a in sorted(set(calees)):
    print('\n  --- VA 0x%x  RVA 0x%x ---' % (a, a - BASE))
    show(a, n=14, maxb=64)

print('\n== 0x6965e0 附近 0x180 字节 hex，找 cc 填充边界与 ret ==')
tva = BASE + 0x6965e0
raw = rd(tva - 0x40, 0x180)
for i in range(0, len(raw), 16):
    va = tva - 0x40 + i
    tag = '  <== 0x6965e0' if va == tva else ''
    print('   0x%x  %s%s' % (va, ' '.join('%02x' % b for b in raw[i:i+16]), tag))
print('  窗口内 0xcc 位置: %s' % [hex(tva - 0x40 + k - tva) for k, b in enumerate(raw) if b == 0xcc])
print('  窗口内 0xc3 位置: %s' % [('+0x%x' % (tva - 0x40 + k - tva)) for k, b in enumerate(raw) if b == 0xc3])

print('\n== 从 0x6965e0 一直线性反汇编到 0x300 字节，遇到第一个 ret/int3-run 停止 ==')
data = rd(tva, 0x300)
n = 0
for i in md.disasm(data, tva):
    off = i.address - tva
    mk = ''
    if i.mnemonic.startswith('ret'): mk = '   <== RET'
    elif i.mnemonic == 'int3': mk = '   <== int3'
    print('   +0x%03x  %-22s %s%s' % (off, i.mnemonic, i.op_str, mk))
    n += 1
    if mk:
        break
    if n > 90:
        print('   ...(超过 90 条仍未遇 ret/int3，可能反汇编已失步)')
        break

print('\n== SitStandOrDescendStart 的 callee 身份 ==')
for a in (0x7ff7c41df0d0, 0x7ff7c2ba3150):
    print('\n  --- VA 0x%x RVA 0x%x ---' % (a, a - BASE))
    show(a, n=20, maxb=96)
