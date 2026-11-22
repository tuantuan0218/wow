# -*- coding: utf-8 -*-
# aura_watch.py - 长时光环监控：玩家+目标堆段内 [100,60000] 值的生死事件
# 过滤已知噪声：624/623/32759/300/255/257/259/260/239
# 输出：tools\aura_watch.log（born/gone 事件 + 地址 + 值）
import ctypes, struct, time, json
import numpy as np

PID = 22312
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    ok = k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), b, n, ctypes.byref(got))
    return b.raw[:got.value] if ok and got.value == n else None

NOISE = {624, 623, 32759, 300, 255, 257, 259, 260, 239, 14526, 8622, 45, 47, 25}
REGIONS = [(0x2701aa50000, 0x8000), (0x27086260000, 0x30000)]
LOG = r"D:\tdsh\wow\tools\aura_watch.log"

def snap():
    out = {}
    for base, size in REGIONS:
        raw = rd(base, size)
        if not raw: continue
        arr = np.frombuffer(raw, dtype='<u4')
        idx = np.nonzero((arr >= 100) & (arr <= 60000))[0]
        for i in idx:
            v = int(arr[i])
            if v in NOISE: continue
            out[(base, int(i)*4)] = v
    return out

prev = snap()
lf = open(LOG, "a", encoding="utf-8")
lf.write(f"=== watch start {time.strftime('%H:%M:%S')} baseline {len(prev)} vals ===\n")
lf.flush()
ROUNDS = 900  # 30 min at 2s
for r in range(ROUNDS):
    time.sleep(2.0)
    try:
        cur = snap()
    except Exception:
        continue
    gone = {k: v for k, v in prev.items() if k not in cur}
    born = {k: v for k, v in cur.items() if k not in prev}
    ts = time.strftime('%H:%M:%S')
    for (base, off), v in gone.items():
        lf.write(f"{ts} GONE {base:#x}+{off:#x} = {v}\n")
    for (base, off), v in born.items():
        lf.write(f"{ts} BORN {base:#x}+{off:#x} = {v}\n")
    if gone or born:
        lf.flush()
    prev = cur
lf.write(f"=== watch end {time.strftime('%H:%M:%S')} ===\n")
lf.close()
