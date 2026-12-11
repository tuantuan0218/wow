# -*- coding: utf-8 -*-
# find_ui_vm.py — 扫描所有 Lua table 头（tt=5 @+0x10），找含 ReloadUI 键的那张 = UI VM 的 _G
import ctypes, struct, sys, ctypes.wintypes as wt
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 45636
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)


def rd(va, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0


def b1(va):
    d = rd(va, 1)
    return d[0] if d else 0


def table_keys(tbl, limit=100000):
    """列出表的所有键名"""
    ln = b1(tbl + 0x13)
    if ln >= 31:
        return []
    slots = 1 << ln
    if slots > (1 << 18):
        return []
    node = q(tbl + 0x28)
    if not (0x10000000000 < node < 0x800000000000):
        return []
    out = []
    for i in range(min(slots, limit)):
        nk = node + i * 48
        kptr = q(nk + 24)
        if not (0x10000000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nm = rd(kptr + 0x20, 32).split(b'\x00')[0].decode('utf-8', 'replace')
        out.append((nm, q(nk), b1(nk + 8)))
    return out


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('PartitionId', wt.DWORD),
                ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD),
                ('Protect', wt.DWORD), ('Type', wt.DWORD)]


cands = []
addr = 0
scanned = 0
while addr < 0x7FFFFFFEFFFF:
    mbi = MBI()
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    size = mbi.RegionSize
    if size == 0:
        break
    if mbi.State == 0x1000 and mbi.Type == 0x20000 and mbi.Protect in (0x04, 0x40) and 48 <= size <= 32 * 1024 * 1024:
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t(0)
        if k32.ReadProcessMemory(h, ctypes.c_void_p(mbi.BaseAddress), buf, size, ctypes.byref(got)) and got.value > 0x40:
            data = buf.raw[:got.value]
            scanned += len(data)
            # 表头位置：tt 字节在 H+0x10 处 == 5
            # 用 numpy 找所有 position 使 data[pos]==5，然后 pos-0x10 是候选 H
            arr = np.frombuffer(data, dtype=np.uint8)
            pos5 = np.nonzero(arr == 5)[0]
            for p in pos5:
                H = mbi.BaseAddress + int(p) - 0x10
                if H < mbi.BaseAddress:
                    continue
                if (int(p) - 0x10) % 8 != 0:
                    continue
                ln = data[int(p) + 3] if int(p) + 3 < len(data) else 99
                if ln >= 18:      # _G 大表 lsizenode 可能到 16-20；限 <18 避免超慢
                    continue
                cands.append(H)
    addr += size
print(f'扫描 {scanned/1e6:.0f}MB，tt=5 候选表头 {len(cands)}')
# 验证每个候选：node 指针有效 + 含 ReloadUI
found = []
for H in cands:
    np_ = q(H + 0x28)
    if not (0x10000000000 < np_ < 0x800000000000):
        continue
    ks = table_keys(H, limit=200000)
    if not ks:
        continue
    names = {k[0] for k in ks}
    if 'ReloadUI' in names and ('print' in names or 'UnitAura' in names or 'SlashCmdList' in names):
        found.append((H, len(ks), names))
print(f'含 ReloadUI 的表: {len(found)}')
for H, n, names in found:
    marks = [x for x in ('print', 'ReloadUI', 'UnitAura', 'SlashCmdList', 'C_AddOns', '_G', 'GetTime', 'BuffProbe', 'BPS') if x in names]
    print(f'  ★ 表 @{H:#x} 键数={n:6d} 命中={marks}')
