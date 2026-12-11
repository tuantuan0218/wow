# -*- coding: utf-8 -*-
# aura_watch2.py v2 - 60 分钟监控：born/gone + maxhp/f2c 变化标记
# maxhp 跳变（1557↔2851）= 韧类 buff 上/掉身铁信号，同秒 BORN = buff 条目
import ctypes, struct, time
import numpy as np

PID = 22312
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    ok = k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), b, n, ctypes.byref(got))
    return b.raw[:got.value] if ok and got.value == n else None

def u32(va):
    d = rd(va, 4)
    return struct.unpack('<I', d)[0] if d else 0

NOISE = {624, 623, 625, 32759, 32512, 300, 255, 257, 259, 260, 239, 14526, 8622,
         45, 47, 25, 512, 159, 102, 225, 286, 287, 158, 156, 200, 277, 514, 515,
         8106, 17312, 3000, 1523, 698, 9371, 4347, 8758, 5234}
REGIONS = [(0x2701aa50000, 0x8000), (0x27086260000, 0x30000)]
LOG = r"D:\tdsh\wow\tools\aura_watch2.log"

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

prev_vals = snap()
prev_hp = u32(0x2701aa51f08)
prev_mhp = u32(0x2701aa51f10)
prev_f2c = u32(0x2701aa51f2c)
lf = open(LOG, "a", encoding="utf-8")
lf.write(f"=== v2 start {time.strftime('%H:%M:%S')} hp={prev_hp} maxhp={prev_mhp} f2c={prev_f2c} baseline {len(prev_vals)} ===\n")
lf.flush()
ROUNDS = 1800  # 60 min
for r in range(ROUNDS):
    time.sleep(2.0)
    try:
        cur = snap()
        hp, mhp, f2c = u32(0x2701aa51f08), u32(0x2701aa51f10), u32(0x2701aa51f2c)
    except Exception:
        continue
    ts = time.strftime('%H:%M:%S')
    if mhp != prev_mhp or f2c != prev_f2c:
        lf.write(f"{ts} MARK maxhp {prev_mhp}->{mhp} f2c {prev_f2c}->{f2c} hp={hp}\n")
        lf.flush()
        prev_mhp, prev_f2c = mhp, f2c
    gone = {k: v for k, v in prev_vals.items() if k not in cur}
    born = {k: v for k, v in cur.items() if k not in prev_vals}
    for (base, off), v in gone.items():
        lf.write(f"{ts} GONE {base:#x}+{off:#x} = {v}\n")
    for (base, off), v in born.items():
        lf.write(f"{ts} BORN {base:#x}+{off:#x} = {v}\n")
    if gone or born:
        lf.flush()
    prev_vals = cur
lf.write(f"=== v2 end {time.strftime('%H:%M:%S')} ===\n")
lf.close()
