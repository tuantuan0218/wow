# -*- coding: utf-8 -*-
# ahpuppet_watch.py — 监视 target：owner 鼠标点中拍卖师的瞬间自动 InteractUnit 开窗
# 用法: python ahpuppet_watch.py <pid> [--timeout 600]
import sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from ahpuppet import AHPuppet

pid = int(sys.argv[1])
timeout = 600
if '--timeout' in sys.argv:
    timeout = int(sys.argv[sys.argv.index('--timeout') + 1])

p = AHPuppet(pid)
print(f'监视中（{timeout}s）：等 owner 点中拍卖师...', flush=True)
t0 = time.time()
while time.time() - t0 < timeout:
    r = p.send_cmd(1, wait=3.0)   # 命令 1=安全版：只报告 target 状态
    if r['ack'] == 10 and '已是拍卖师' in (r['msg'] or ''):
        print(f'>>> 命中！{r["msg"]}', flush=True)
        r2 = p.send_cmd(2, wait=5.0)  # InteractUnit
        print(f'>>> interact ack={r2["ack"]:.0f} msg={r2["msg"]}', flush=True)
        sys.exit(0 if r2['ack'] == 20 else 2)
    time.sleep(2)
print('超时未命中')
sys.exit(1)
