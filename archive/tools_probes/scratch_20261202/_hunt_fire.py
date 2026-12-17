# -*- coding: utf-8 -*-
# _hunt_fire.py — 用 dur=600000 指纹全内存搜活体心火记录（不依赖 sid / 32B 对齐）
# 判据：任意 4B 位偏移上出现 u32==600000(±5000)，且其 +4 位是 end_tick ∈ (now, now+dur]
import ctypes, ctypes.wintypes as wt, sys, struct, time
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 40700

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('PartitionId', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]


def regions_all():
    rs = []
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            rs.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return rs


def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


now = k32.GetTickCount()
print(f'now_tick={now}')

hits = []
t0 = time.time()
for base, size in regions_all():
    off = 0
    while off < size:
        n = min(16 * 1024 * 1024, size - off)
        data = rd(base + off, n)
        if not data:
            off += n
            continue
        # 按 4B 步长滑动，找 dur 后紧跟未来 end_tick
        usable = (len(data) // 4) * 4 - 8
        if usable > 0:
            arr = np.frombuffer(data[:usable], dtype='<u4')
            dur = arr[:-2].astype(np.int64)
            end = arr[1:-1].astype(np.int64)
            m = (np.abs(dur - 600000) <= 5000) & (end > now) & (end <= now + 620000)
            for i in np.nonzero(m)[0]:
                va = base + off + int(i) * 4
                hits.append(va)
        off += n
print(f'扫完 {time.time()-t0:.1f}s，dur=600000+未来end 命中 {len(hits)} 处')

# 对每处命中，回看 -32B 前是否是完整记录（找 sid / u5 / serial）
print('\n=== 命中详情（前 20）===')
for va in hits[:20]:
    st = rd(va - 32, 64)
    if len(st) < 64:
        st = rd(va - 8, 40)
        base_va = va - 8
    else:
        base_va = va - 32
    u = struct.unpack('<%dI' % (len(st) // 4), st)
    print(f'{va:#x}  ({len(st)}B from {base_va:#x}): {u}')
