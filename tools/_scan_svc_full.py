# -*- coding: utf-8 -*-
# _scan_svc_full.py — 全内存流式扫 overrideArchive → svc 对象 → .data 槽（2026-12-09）
# 只读；流式逐 region 处理，不整载内存。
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

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

# .data 全量（找槽用）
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
addr = 0
mbi = MBI()
svc_hits = []
regions = 0
while addr < 0x7FFFFFFEFFFF:
    if k32.VirtualQueryEx(ctypes.c_void_p(h), ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)) == 0:
        break
    rsz = int(mbi.RegionSize)
    base_ = int(mbi.BaseAddress or 0)
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x04, 0x08, 0x40) and base_ != BASE:
        raw = rd(base_, rsz)
        if raw:
            regions += 1
            off = 0
            while True:
                j = raw.find(NEEDLE, off)
                if j < 0:
                    break
                inst = base_ + j
                P = inst - 0x88
                # svc 对象校验：+0x120 u32 默认值（和谐=1）
                v120 = struct.unpack('<I', rd(P + 0x120, 4))[0] if P > 0x10000 else 0
                svc_hits.append((inst, P, v120))
                off = j + 1
    addr = base_ + rsz
    if addr <= base_:
        break
print(f'扫过 {regions} region, {time.time()-t0:.0f}s; overrideArchive 实例 {len(svc_hits)}:')
for inst, P, v120 in svc_hits[:20]:
    print(f'  inst={inst:#x} P={P:#x} +0x120={v120}')

# 对每个候选 P：.data 找指向 P 的槽 → svc_rva；验证 uncensor=svc±0xB8
for inst, P, v120 in svc_hits:
    if v120 != 1:
        continue
    hits = np.nonzero(darr == np.uint64(P))[0]
    for i in hits:
        rva = DATA_VA + 8 * int(i)
        ubA = rd(BASE + rva + 0xB8, 1)
        ubB = rd(BASE + rva - 0xB8, 1)
        print(f'>>> svc_rva={rva:#x} P={P:#x}')
        print(f'    uncensor A (svc+0xB8)={rva+0xB8:#x} byte={ubA.hex() if ubA else "?"}')
        print(f'    uncensor B (svc-0xB8)={rva-0xB8:#x} byte={ubB.hex() if ubB else "?"}')
        # 槽位详情
        for so in (0x08, 0x50, 0x118, 0x160):
            sv = q(P + so)
            sb = rd(sv, 2) if sv else b''
            print(f'    slot+{so:#x} -> {sv:#x} {sb[:1]!r}')
print(f'总耗时 {time.time()-t0:.0f}s')
