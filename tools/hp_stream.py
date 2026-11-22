# -*- coding: utf-8 -*-
# ⚠ 地址表（下方 ADDRS）为 2026-11-22 锁定的进程内硬编码地址，游戏每次重启失效——
# 重启后需重新锁定向导（tools/hp_lock.py）拿新地址，勿直接照跑。
# hp_stream.py <pid> [duration_s] - 血量数据层：10Hz 读玩家描述符 -> pb_data.json 原子写
# 字段（2026-11-22 锁定，PID 22312 进程内地址）：
#   HP  = 0x2701aa51f08 （镜像 0x2701aa51c98）
#   ?   = 0x2701aa51f10 / 0x2701aa51ca0 （power/maxhp 候选，变化时自动记录）
#   XY  = 0x2701aa51f6c/0x2701aa51f70 （float 地图坐标）
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, os

PID = int(sys.argv[1])
DUR = int(sys.argv[2]) if len(sys.argv) > 2 else 999999
ADDRS = {
    "hp": 0x2701aa51f08, "hp_mirror": 0x2701aa51c98,
    "f10": 0x2701aa51f10, "ca0": 0x2701aa51ca0,
    "cx": 0x2701aa51f74, "cy": 0x2701aa51f78,
}
OUT = r"D:\tdsh\wow\tools\pb_data.json"
NEIGH_LOG = r"D:\tdsh\wow\tools\hp_neighbors.log"

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
assert h, "OpenProcess fail"

def rd(va, n):
    b = ctypes.create_string_buffer(n); g = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n, ctypes.byref(g)):
        return None
    return b.raw[:g.value]

def u32(va):
    d = rd(va, 4)
    return struct.unpack('<I', d)[0] if d and len(d) == 4 else None

def f32(va):
    d = rd(va, 4)
    return struct.unpack('<f', d)[0] if d and len(d) == 4 else None

def write_atomic(obj):
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    for i in range(10):  # 目标被外部读进程短暂占用时重试
        try:
            os.replace(tmp, OUT)
            return
        except PermissionError:
            time.sleep(0.05)
    try:
        os.remove(tmp)
    except OSError:
        pass

last_hp = None
t0 = time.time()
n = 0
fail = 0
print(f"hp_stream started pid={PID} -> {OUT}", flush=True)
while time.time() - t0 < DUR:
    hp = u32(ADDRS["hp"])
    if hp is None:
        fail += 1
        if fail > 50:
            print("read fail x50, exit"); break
        time.sleep(0.2); continue
    fail = 0
    data = {
        "ts": time.time(),
        "hp": hp,
        "hp_mirror": u32(ADDRS["hp_mirror"]),
        "f10": u32(ADDRS["f10"]),
        "ca0": u32(ADDRS["ca0"]),
        # 坐标已证伪：+0x6c/+0x70 为静态副本，用户跑动时不变，不可信
        "x": None, "y": None,
    }
    write_atomic(data)
    n += 1
    if hp != last_hp:
        print(f"hp {last_hp} -> {hp}", flush=True)
        last_hp = hp
    time.sleep(0.1)
print(f"exit after {n} reads", flush=True)