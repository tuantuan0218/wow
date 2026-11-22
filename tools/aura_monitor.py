# -*- coding: utf-8 -*-
# aura_monitor.py - 监控 aura 池候选区 60s，抓 buff 过期/刷新导致的条目变化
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

START, SIZE = 0x26f263ec000, 0x1C000
ROUNDS = 30
snap_prev = None
events = []
for r in range(ROUNDS):
    raw = rd(START, SIZE)
    if raw:
        arr = np.frombuffer(raw, dtype='<u4')
        # 活跃指纹：值在 [100, 60000] 的 (addr, val) 对
        idx = np.nonzero((arr >= 100) & (arr <= 60000))[0]
        cur = {int(i)*4: int(arr[i]) for i in idx}
        if snap_prev is not None:
            gone = {a: v for a, v in snap_prev.items() if a not in cur}
            born = {a: v for a, v in cur.items() if a not in snap_prev}
            chg = {a: (snap_prev[a], cur[a]) for a in cur if a in snap_prev and snap_prev[a] != cur[a]}
            if gone or born:
                events.append((r, 'gone', {hex(START+a): v for a, v in gone.items()}))
                events.append((r, 'born', {hex(START+a): v for a, v in born.items()}))
                print(f"[r{r}] gone={ {hex(START+a): v for a,v in gone.items()} }")
                print(f"[r{r}] born={ {hex(START+a): v for a,v in born.items()} }")
            if len(chg) < 20 and chg:
                print(f"[r{r}] chg={ {hex(START+a): (o,n) for a,(o,n) in chg.items()} }")
        snap_prev = cur
    time.sleep(2.0)

json.dump([[r, k, d] for r, k, d in events],
          open(r"D:\tdsh\wow\tools\aura_monitor_events.json", "w"), ensure_ascii=False, indent=1)
print(f"done, {len(events)} events")
