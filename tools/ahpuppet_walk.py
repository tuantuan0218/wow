# -*- coding: utf-8 -*-
# ahpuppet_walk.py — 走走停停找拍卖师：命令 7（走 2s）→ 命令 1（TargetUnit）→ 命中即停
# 用法: python ahpuppet_walk.py <pid> [--max 10]
import sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from ahpuppet import AHPuppet

pid = int(sys.argv[1])
max_rounds = 10
if '--max' in sys.argv:
    max_rounds = int(sys.argv[sys.argv.index('--max') + 1])

p = AHPuppet(pid)
for i in range(max_rounds):
    r1 = p.send_cmd(7, wait=3.0)   # 向前走 2 秒（等走完）
    print(f'round {i}: walk ack={r1["ack"]:.0f} msg={r1["msg"]}')
    r2 = p.send_cmd(1, wait=8.0)   # TargetUnit
    print(f'round {i}: target ack={r2["ack"]:.0f} msg={r2["msg"]}')
    if r2['ack'] == 10:
        print(f'>>> 命中拍卖师: {r2["msg"]}')
        r3 = p.send_cmd(2, wait=5.0)  # InteractUnit
        print(f'interact ack={r3["ack"]:.0f} msg={r3["msg"]}')
        sys.exit(0)
    time.sleep(0.5)
print('>>> 未命中（走完轮次上限）')
sys.exit(1)
