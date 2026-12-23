#!/usr/bin/env python3
# vnc_unlock.py — 锁屏解锁：暖机键事件(前10发易被吞) + 每键后FBU冲刷 + 类型密码 + 回车
import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
import vnc_quick as v

def flush(s, w, h):
    try:
        v.grab(s, w, h, 0, 0, 1, 1)
    except Exception:
        pass

def type_pw(warm_n=10):
    s, w, h = v.connect(60)
    print(f'connected {w}x{h}')
    # 暖机：吞键期的无副作用 shift down/up
    for i in range(warm_n):
        v.key(s, 0xFFE1, True); time.sleep(0.05); v.key(s, 0xFFE1, False)
        flush(s, w, h); time.sleep(0.05)
    # 点密码框（两处候选）
    for (x, y) in [(1490, 1445), (1440, 1450), (1490, 1520)]:
        v.click(s, x, y); flush(s, w, h); time.sleep(0.4)
    # 逐键输入 + 每键冲刷
    M = {'k': 0x6B, 'l': 0x6C, ';': 0x3B, "'": 0x27}
    for ch in "kl;'":
        v.key(s, M[ch], True); time.sleep(0.08)
        v.key(s, M[ch], False); time.sleep(0.12)
        flush(s, w, h); time.sleep(0.15)
    time.sleep(0.5)
    v.key(s, 0xFF0D, True); time.sleep(0.1); v.key(s, 0xFF0D, False)
    flush(s, w, h)
    s.close()
    print('typed+enter done')

if __name__ == '__main__':
    type_pw(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
