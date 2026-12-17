# -*- coding: utf-8 -*-
# _measure_latency.py — 精确测量补 buff 各段延迟（带文件读重试）
import ctypes, ctypes.wintypes as wt, json, time, sys, os

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import send_key as sk

PID = 40700
AURA = r'D:\tdsh\wow\tools\aura_data.json'


def read_retry(n=50):
    for _ in range(n):
        try:
            return json.load(open(AURA, encoding='utf-8'))
        except PermissionError:
            pass
        except Exception:
            return None
    return None


def snap():
    d = read_retry()
    if not d:
        return {}, 0
    return {a['spellId']: a['end_left_ms'] / 1000.0 for a in d.get('auras', [])}, d.get('ts', 0)


def wait_for(cond, timeout, poll=0.001):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        r = cond()
        if r:
            return True, time.perf_counter() - t0, r
        time.sleep(poll)
    return False, time.perf_counter() - t0, None


print('=== 段1：SendInput → reader 看到心火刷新 ===')
before, tsb = snap()
print('按下前: 心火 %.1fs (reader age %.0fms)'
      % (before.get(8914, -1), (time.time() - tsb) * 1000))

hwnds = sk.wins_of(PID)
if not hwnds:
    print('[!] 无游戏窗口'); sys.exit(1)
print('焦点:', sk.focus(hwnds[0]))

t0 = time.perf_counter()
sk.press(0xBF)
t1 = time.perf_counter()
print('SendInput 耗时: %.1f ms' % ((t1 - t0) * 1000))

base = before.get(8914, 0)
ok, dt, val = wait_for(lambda: (lambda s: s.get(8914, 0) > base + 100)(snap()[0]),
                       timeout=10.0, poll=0.002)
print('→ 施法落地到 reader 可见: %s %.0f ms (心火 %s→%.0fs)'
      % ('成功' if ok else '超时', dt * 1000,
         '%.0f' % base, (val or {}).get(8914, 0) if ok else -1))
print()

print('=== 段2：reader 刷新频率 ===')
gaps = []
last = read_retry().get('ts', 0) if read_retry() else 0
t0 = time.perf_counter()
while time.perf_counter() - t0 < 1.5:
    d = read_retry()
    if d and d.get('ts') != last:
        gaps.append(d['ts']); last = d['ts']
    time.sleep(0.0002)
if len(gaps) > 2:
    iv = sorted([(gaps[i + 1] - gaps[i]) * 1000 for i in range(len(gaps) - 1)])
    print('写入间隔: 中位 %.1fms 最小 %.1fms 最大 %.1fms'
          % (iv[len(iv) // 2], iv[0], iv[-1]))
print()

print('=== 段3：keeper 检测到「缺失」的延迟 ===')
# 原理：keeper 每轮读文件。若 reader 已写「缺」，keeper 最晚 SCAN_INTERVAL 后发现
print('keeper SCAN_INTERVAL = 50ms（已在代码中确认）')
print('→ 最坏检测延迟 50ms + reader 写入延迟 25ms = 75ms')
