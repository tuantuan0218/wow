# -*- coding: utf-8 -*-
# find_l2.py — 堆扫 lua_State（tt=8 @+0x10），交叉 g+0xd0==L 找 mainthread，
# 再扫 .data 找指向 g 或 L 的稳定全局
# 用法：python find_l2.py <pid>
import ctypes, ctypes.wintypes as wt, struct, sys, json
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x043A, False, PID)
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

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def valid(p):
    return 0x10000 < p < 0x800000000000

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

regions = []; addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    b = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x04, 0x08, 0x40):
        regions.append((b, mbi.RegionSize))
    addr = b + max(mbi.RegionSize, 0x1000)

CH = 16 * 1024 * 1024
cands = []
for rb, rs in regions:
    off = 0
    while off < rs:
        n = min(CH, rs - off)
        data = rd(rb + off, n)
        if not data:
            off += n; continue
        arr = np.frombuffer(data[:len(data) // 8 * 8], dtype='<u8')
        # tt=8 在 +0x10 → qword[L+0x10] 的最低字节（little-endian）
        for i in np.nonzero((arr & np.uint64(0xFF)) == np.uint64(8))[0]:
            L = rb + off + int(i) * 8 - 0x10
            top, base = q(L + 0x28), q(L + 0x30)
            g, ci = q(L + 0x38), q(L + 0x40)
            if not (valid(top) and valid(base) and valid(g) and valid(ci)):
                continue
            if not (base <= top and top - base < 0x400000):
                continue
            mt = q(g + 0xd0)
            cands.append((L, top, base, g, ci, mt))
            print(f'[L?] {L:#x} top={top:#x} base={base:#x} g={g:#x} mainthread?{mt == L} ({mt:#x})', flush=True)
        off += n
print(f'候选 {len(cands)} 个')
main_Ls = [c for c in cands if c[5] == c[0]]
print(f'mainthread 判定: {len(main_Ls)} 个')
for L, top, base, g, ci, mt in main_Ls:
    print(f'  mainthread L={L:#x} g={g:#x}')
    # 扫 .data 找指向 L 或 g 的指针
    hdr = rd(BASE, 0x1000)
    pe = struct.unpack_from('<I', hdr, 0x3C)[0]
    nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
    opt = pe + 24
    sec_off = opt + struct.unpack_from('<H', hdr, pe + 20)[0]
    for i in range(nsec):
        o = sec_off + i * 40
        nm = hdr[o:o + 8].rstrip(b'\0').decode(errors='replace')
        if nm != '.data':
            continue
        vs, va = struct.unpack_from('<II', hdr, o + 8)
        off = 0
        while off < vs:
            n2 = min(CH, vs - off)
            chunk = rd(BASE + va + off, n2)
            if chunk:
                a2 = np.frombuffer(chunk[:len(chunk) // 8 * 8], dtype='<u8')
                for tgt, tag in ((L, 'L'), (g, 'g')):
                    for i2 in np.nonzero(a2 == tgt)[0]:
                        print(f'    .data+{va + off + int(i2) * 8:#x} -> {tag}', flush=True)
            off += n2
