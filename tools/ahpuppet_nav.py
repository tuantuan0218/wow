# -*- coding: utf-8 -*-
# ahpuppet_nav.py — 向目标坐标推进：走 2s → 测位置 → 比距离 → 到位后 Target+Interact
import sys, time, math
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from ahpuppet import AHPuppet

pid = int(sys.argv[1])
TX, TY = 0.623, 0.723   # 拍卖行目标（暴风城贸易区）
p = AHPuppet(pid)

def parse_pos(msg):
    # msg: 'map=... zone=... pos=0.6144, 0.7054'
    if 'pos=' not in msg: return None
    part = msg.split('pos=')[1]
    try:
        x, y = [float(v) for v in part.split(',')]
        return x, y
    except: return None

def parse_world(msg):
    if 'world ' not in msg: return None
    part = msg.split('world ')[1]
    try:
        vals = part.split()
        return float(vals[0]), float(vals[1])
    except: return None

for i in range(15):
    r4 = p.send_cmd(4, wait=5.0)
    pos = parse_pos(r4['msg'])
    print(f'round {i}: {r4["msg"]}')
    if pos is None:
        print('!! 拿不到位置'); time.sleep(1); continue
    x, y = pos
    dist = math.hypot(x - TX, y - TY)
    print(f'  距离目标: {dist:.4f}（地图单位，1≈110码）')
    if dist < 0.008:   # ≈25码，够 InteractUnit 隔墙距离
        print('>>> 已到位，Target+Interact')
        r1 = p.send_cmd(1, wait=8.0)
        print('  target:', r1['msg'])
        if r1['ack'] == 10:
            r2 = p.send_cmd(2, wait=5.0)
            print('  interact:', r2['msg'])
            sys.exit(0 if r2['ack'] == 20 else 2)
        sys.exit(1)
    # 转向：根据方向偏差调转（简单策略：走 2s 后看位置变化，若远离则转 90°）
    r7 = p.send_cmd(7, wait=3.5)   # 走 2 秒
    r4b = p.send_cmd(4, wait=5.0)
    pos2 = parse_pos(r4b['msg'])
    if pos2:
        x2, y2 = pos2
        d2 = math.hypot(x2 - TX, y2 - TY)
        if d2 > dist:
            # 走反了：左转 1.5s（~135°）
            p.send_cmd(7.5, wait=3.0)
            print(f'  走远了（{dist:.4f}→{d2:.4f}），左转')
        else:
            print(f'  接近中（{dist:.4f}→{d2:.4f}）')
print('>>> 未到位（轮次上限）')
sys.exit(1)
