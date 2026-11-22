# -*- coding: utf-8 -*-
# aura_scan.py - 在玩家/目标单位记录附近扫 spell ID 密集区（光环数组形态）
# 形态判据：滑动窗口 8 个 u32，>=5 个落在 [100, 500000]（spell ID 范围）
#          且窗口内无 float 形态主导（1.0=1065353216 等）
import ctypes, struct, sys

PID = 22312
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess failed'

def rd(va, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    ok = k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), b, n, ctypes.byref(got))
    return b.raw[:got.value] if ok and got.value == n else None

FLOATISH = {1065353216, 1056964608, 1069547520, 1073741824, 1077936128}

def scan(label, center, before, after):
    va0 = center - before
    size = before + after
    raw = rd(va0, size)
    if not raw:
        print(f'{label}: READ FAIL {hex(va0)}+{hex(size)}')
        return
    n = size // 4
    vals = struct.unpack(f'<{n}I', raw)
    print(f'=== {label} base={hex(va0)} span={hex(size)} ===')
    hits = 0
    i = 0
    while i + 8 <= n:
        w = vals[i:i+8]
        inrange = sum(1 for v in w if 100 <= v <= 500000 and v not in FLOATISH)
        if inrange >= 5:
            # 打印窗口及前后文
            lo = max(0, i-4); hi = min(n, i+12)
            print(f'  HIT @+{hex(i*4)} ({hex(va0+i*4)}):')
            for j in range(lo, hi, 8):
                print('   ', hex(va0+j*4), ' '.join(str(v) for v in vals[j:j+8]))
            hits += 1
            i += 8  # 跳过已报窗口
        else:
            i += 1
    print(f'  -> {hits} hit windows')

# 玩家记录：hp=0x2701aa51f08，镜像=0x2701aa51c98（记录块从 ~c00 向后延伸）
scan('PLAYER', 0x2701aa51f08, 0x1800, 0x800)
# 目标记录：top 簇 0x27086279bc8（2181 区往前）
scan('TARGET', 0x27086279bc8, 0x1800, 0x800)
