# -*- coding: utf-8 -*-
# wide_aura_scan.py - 大范围扫玩家/目标单位数据块找 spell ID 密集数组（光环条目形态）
# 判据：窗口 8 个 u32 中 >=4 个在 [100, 500000]，且窗口无 float 形态主导
import ctypes, struct, sys, json
import numpy as np

PID = 22312
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    ok = k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), b, n, ctypes.byref(got))
    return b.raw[:got.value] if ok and got.value == n else None

FLOATISH = {1065353216, 1056964608, 1069547520, 1073741824, 1077936128, 0, 0x3F800000}

def scan(label, start, size):
    print(f'=== {label} {hex(start)}..{hex(start+size)} ===')
    found = []
    CH = 0x100000
    for off in range(0, size, CH):
        raw = rd(start + off, min(CH, size - off))
        if not raw: continue
        n = len(raw) // 4
        arr = np.frombuffer(raw[:n*4], dtype='<u4').astype(np.int64)
        # 窗口计数：8 步长滑窗命中数
        inr = ((arr >= 100) & (arr <= 500000))
        # 前缀和滑窗
        cs = np.concatenate([[0], np.cumsum(inr)])
        w = 8
        cnt = cs[w:] - cs[:-w]
        idx = np.nonzero(cnt >= 4)[0]
        for i in idx[:5]:
            va = start + off + int(i)*4
            # 展示窗口
            win = arr[i:i+16]
            vals = ' '.join(str(v) for v in win)
            print(f'  @ {hex(va)}: {vals}')
            found.append((hex(va), [int(v) for v in win]))
    return found

all_found = []
all_found += scan('PLAYER_wide', 0x2701aa40000, 0x30000)
all_found += scan('TARGET_wide', 0x27086260000, 0x30000)
json.dump(all_found, open(r'D:\tdsh\wow\tools\wide_aura_hits.json', 'w'), indent=1)
print(f'total hits: {len(all_found)}')
