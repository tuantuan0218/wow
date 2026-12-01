# -*- coding: utf-8 -*-
# _test_fire_latency.py — 主动测试心火补挂延迟
# 做法：找出游戏内存中心火记录的真实地址，把它的 end_tick 改成已过期
#      （模拟 buff 消失），然后测 reader 多久报告缺失、keeper 多久补上。
# 注意：这是主动修改游戏内存，会真的让心火消失——测试完 keeper 会补回来。
import ctypes, ctypes.wintypes as wt, struct, time, sys, json

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AURA = r'D:\tdsh\wow\tools\aura_data.json'
PID = 40700

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                   ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)


def read_aura():
    for _ in range(100):
        try:
            return json.load(open(AURA, encoding='utf-8'))
        except PermissionError:
            pass
    return None


def fire_left():
    d = read_aura()
    if not d:
        return None, None
    for a in d.get('auras', []):
        if a['spellId'] == 8914:
            return a['end_left_ms'] / 1000.0, a['addr']
    return None, None


left, addr = fire_left()
print('当前心火剩余 %.0fs @ %s' % (left or -1, addr))
if not addr:
    print('[!] 心火不在，无法测试'); sys.exit(1)

va = int(addr, 16)
raw = ctypes.create_string_buffer(16)
got = ctypes.c_size_t(0)
k32.ReadProcessMemory(h, ctypes.c_void_p(va), raw, 16, ctypes.byref(got))
dur, end, st, ser = struct.unpack('<4I', raw.raw)
print('内存记录: dur=%d end=%d st=%d serial=%d' % (dur, end, st, ser))

# 把 end_tick 改成已过期 1 秒（模拟 buff 消失）
now = k32.GetTickCount()
bad = struct.pack('<I', (now - 1000) & 0xFFFFFFFF)
t_kill = time.perf_counter()
ok = k32.WriteProcessMemory(h, ctypes.c_void_p(va + 4), bad, 4, None)
if not ok:
    print('[!] 写入失败'); sys.exit(1)
print('已把心火 end_tick 改为过期（模拟消失）')
print('开始计时，观察 reader 多久报告缺失、keeper 多久补上…')

# 等 reader 报告心火不在
t_reader = None
while time.perf_counter() - t_kill < 5:
    l, _ = fire_left()
    if l is None:
        t_reader = (time.perf_counter() - t_kill) * 1000
        print('→ reader 报告心火缺失: %.0f ms' % t_reader)
        break
    time.sleep(0.002)
if t_reader is None:
    print('[!] reader 5 秒内没报告缺失')

# 等 keeper 补上（reader 重新看到心火且剩余 > 300s）
t_fix = None
while time.perf_counter() - t_kill < 30:
    l, _ = fire_left()
    if l is not None and l > 300:
        t_fix = (time.perf_counter() - t_kill) * 1000
        print('→ keeper 补上（剩余 %.0fs）: %.0f ms' % (l, t_fix))
        break
    time.sleep(0.005)
if t_fix is None:
    print('[!] 30 秒内没补上')
else:
    print()
    print('=== 结论 ===')
    print('检测延迟: %.0f ms' % (t_reader or -1))
    print('补挂总延迟: %.0f ms' % t_fix)
