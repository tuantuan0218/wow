# -*- coding: utf-8 -*-
# _scan_svc_deref.py — 71346 svc 槽定位（指针解引用版，2026-12-09）
# 假设 H2：.data 槽 v → P=q(v)，P+0x88 是**指针**→ 名字 "overrideArchive"
# 同时复验内联版。附加：对已知候选 P（float 1.0 对象）做全内存指针回查。
import ctypes, ctypes.wintypes as wt, struct, sys, time
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 26996
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x043A, False, PID)
assert h, 'OpenProcess fail'

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), mods, ctypes.sizeof(mods), ctypes.byref(need), 0x03)
mi = MI()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll

def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

e = struct.unpack('<I', rd(BASE + 0x3C, 4))[0]
pe = rd(BASE + e, 0x400)
nsec = struct.unpack('<H', pe[6:8])[0]
opt = struct.unpack('<H', pe[20:22])[0]
DATA_VA = DATA_SZ = 0
for i in range(nsec):
    s = rd(BASE + e + 24 + opt + i * 40, 40)
    if s[:8].rstrip(b'\x00') == b'.data':
        DATA_SZ, DATA_VA = struct.unpack('<II', s[8:16])
        break
data = rd(BASE + DATA_VA, DATA_SZ)
darr = np.frombuffer(data[:len(data)//8*8], dtype=np.uint64)
print(f'.data VA={DATA_VA:#x} VSize={DATA_SZ:#x}')

NEEDLE = b'overrideArchive\x00'
t0 = time.time()
# 候选槽：.data 中堆范围指针（排除 .data 自身/模块内）
lo, hi = 0x100000000, 0x800000000000
mask = (darr > np.uint64(lo)) & (darr < np.uint64(hi))
idx = np.nonzero(mask)[0]
print(f'.data 堆范围指针候选: {len(idx)}, {time.time()-t0:.1f}s')

hit_cnt = 0
for i in idx:
    v = int(darr[i])
    name = rd(v + 0x88, 16)
    if name.startswith(NEEDLE[:8]):
        full = name[:15]
        rva = DATA_VA + 8 * int(i)
        if full == NEEDLE[:15]:
            # 解引用版命中；读 +0x120 等
            n2 = rd(v + 0x88, 16)
            v120 = rd(v + 0x120, 12)
            v88p = q(v + 0x88)
            print(f'DEREF-HIT svc_rva={rva:#x} P={v:#x} name={n2!r}')
            print(f'   +0x120 12B={v120.hex()}  name_ptr={v88p:#x}')
            # 槽位
            for so in (0x08, 0x50, 0x118, 0x160):
                sv = q(v + so)
                sb = rd(sv, 2) if sv else b''
                print(f'   slot+{so:#x} -> {sv:#x} {sb[:1]!r}')
            # uncensor 邻域 byte
            for d in (0xB8, -0xB8):
                ub = rd(BASE + rva + d, 1)
                print(f'   uncensor? rva{d:+#x}={rva+d:#x} byte={ub.hex() if ub else "?"}')
            hit_cnt += 1
print(f'解引用版命中 {hit_cnt}, 总耗时 {time.time()-t0:.0f}s')

# 已知候选 P=0x1ef68482860（float 1.0）：全内存指针回查（谁指向 P 或 P±小偏移）
P = 0x1ef68482860
ptrs = {P + d for d in (0, -8, 8, -0x10, 0x10)}
parr = np.array(sorted(ptrs), dtype=np.uint64)
addr = 0
mbi = MBI()
class MBI2(ctypes.Structure):
    _fields_ = MBI._fields_
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI2), ctypes.c_size_t]
mbi2 = MBI2()
t1 = time.time()
found = []
while addr < 0x7FFFFFFEFFFF:
    if k32.VirtualQueryEx(ctypes.c_void_p(h), ctypes.c_void_p(addr), ctypes.byref(mbi2), ctypes.sizeof(mbi2)) == 0:
        break
    rsz = int(mbi2.RegionSize)
    base_ = int(mbi2.BaseAddress or 0)
    if mbi2.State == 0x1000 and (mbi2.Protect & 0xFF) in (0x04, 0x08, 0x40) and base_ != BASE:
        raw = rd(base_, rsz)
        if raw:
            arr = np.frombuffer(raw[:len(raw)//8*8], dtype=np.uint64)
            m = np.isin(arr, parr)
            for j in np.nonzero(m)[0]:
                found.append((hex(base_ + 8*int(j)), hex(int(arr[j])), base_ != BASE + DATA_VA))
    addr = base_ + rsz
    if addr <= base_:
        break
print(f'P={P:#x} 指针回查 {len(found)} 处 ({time.time()-t1:.0f}s):')
for f in found[:30]:
    print('  at', f[0], '->', f[1])
