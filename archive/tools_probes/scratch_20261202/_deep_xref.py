# -*- coding: utf-8 -*-
# _deep_xref.py — 字节级 call/jmp rel32 + RIP-rel 数据引用 全模块 xref（只读、不解码依赖）
# 用法: python _deep_xref.py <pid> <target_rva_hex>
import ctypes, ctypes.wintypes as wt, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone
PID = int(sys.argv[1]); TGT = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
IMG = mi.SizeOfImage
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86
TA = BASE + TGT
print('target RVA 0x%x ABS 0x%x  扫描 ImageSize 0x%x' % (TGT, TA, IMG))
# 分块读全模块
CH = 0x400000
raw = b''
for off in range(0, IMG, CH):
    d = rd(BASE + off, min(CH, IMG - off))
    if len(d) != min(CH, IMG - off):
        d = d + b'\x00' * (min(CH, IMG - off) - len(d))
    raw += d
print('读入 %d bytes' % len(raw))


def vaof(i):
    return BASE + i


def istext(i):
    # 粗略：只报告反汇编得通的
    return True


# 1) call rel32  E8
hits = []
for i in range(len(raw) - 5):
    if raw[i] == 0xE8:
        disp = struct.unpack_from('<i', raw, i + 1)[0]
        if vaof(i) + 5 + disp == TA:
            hits.append((i, 'call'))
# 2) jmp rel32  E9
for i in range(len(raw) - 5):
    if raw[i] == 0xE9:
        disp = struct.unpack_from('<i', raw, i + 1)[0]
        if vaof(i) + 5 + disp == TA:
            hits.append((i, 'jmp'))
# 3) jcc rel32  0F 8x
for i in range(len(raw) - 6):
    if raw[i] == 0x0F and 0x80 <= raw[i + 1] <= 0x8F:
        disp = struct.unpack_from('<i', raw, i + 2)[0]
        if vaof(i) + 6 + disp == TA:
            hits.append((i, 'jcc'))
# 4) RIP-rel 数据引用 (ModRM 05/0D/15/1D/25/2D/35/3D mod=00 rm=101)
for i in range(len(raw) - 8):
    b = raw[i]
    if b & 0xC7 == 0x05 and (b >> 6) == 0:
        disp = struct.unpack_from('<i', raw, i + 1)[0]
        if vaof(i) + 5 + disp == TA:
            hits.append((i, 'riprel?'))
print('\n命中 %d 处（字节级，含误报）:' % len(hits))
for i, kind in hits:
    va = vaof(i)
    print('  rva 0x%-9x  %-9s  bytes=%s' % (i, kind, raw[i:i + 10].hex(' ')))
