# -*- coding: utf-8 -*-
# _latency_test.py — 真实验证「buff 缺失 → keeper 补上」的端到端延迟
# 做法：持续监测 aura_data.json，检测到某 buff 消失时记时；
#       再等它重新出现时记时；两者之差 = 完整闭环延迟。
# 用法：先跑本脚本，然后游戏内手动点掉 buff。
import json, time, sys, os

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AURA = r'D:\tdsh\wow\tools\aura_data.json'
NAMES = {8914: '心火', 2791: '灵', 19852: '韧'}


def snap():
    for _ in range(200):
        try:
            d = json.load(open(AURA, encoding='utf-8'))
            return set(d.get('present') or []), {a['spellId']: a['end_left_ms'] / 1000 for a in d.get('auras', [])}
        except PermissionError:
            pass
        except Exception:
            return None, {}
    return None, {}


print('监测中（5ms 采样）。请在游戏里点掉一个 buff…', flush=True)
last = None
gone_at = {}      # sid -> 消失时刻
while True:
    cur, left = snap()
    if cur is None:
        time.sleep(0.005)
        continue
    if last is not None:
        for sid in last - cur:
            gone_at[sid] = time.perf_counter()
            print('[%.3f] %s 消失' % (time.time(), NAMES.get(sid, sid)), flush=True)
        for sid in cur - last:
            if sid in gone_at:
                dt = (time.perf_counter() - gone_at[sid]) * 1000
                print('[%.3f] %s 补上 ← 闭环 %.0f ms' % (time.time(), NAMES.get(sid, sid), dt), flush=True)
                del gone_at[sid]
            else:
                print('[%.3f] %s 出现' % (time.time(), NAMES.get(sid, sid)), flush=True)
    last = cur
    time.sleep(0.005)
