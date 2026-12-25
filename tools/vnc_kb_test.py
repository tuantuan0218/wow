#!/usr/bin/env python3
# vnc_kb_test.py — 解锁态 VNC 键盘测试: 暖机+Esc, 观察弹窗是否消失
import socket, struct, sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
from vnc_ev import connect, pointer, keyev

s = connect()
print('connected', flush=True)

# 1) 暖机: 12 次 shift down/up (无害键), 前~10 键被吞
for i in range(12):
    keyev(s, 0xFFE1, True); time.sleep(0.06)
    keyev(s, 0xFFE1, False); time.sleep(0.06)
print('warmup done', flush=True)

# 2) 指针移动测试: 移到 (2000,1000) 物理
pointer(s, 2000, 1000, 0)
time.sleep(0.5)
print('pointer moved to 2000,1000', flush=True)

# 3) 真实 Esc x2 (两个 UNC 弹窗各一个)
for i in range(2):
    keyev(s, 0xFF1B, True); time.sleep(0.08)
    keyev(s, 0xFF1B, False); time.sleep(0.8)
print('esc x2 sent', flush=True)

# 4) 回车 x1 (默认按钮)
keyev(s, 0xFF0D, True); time.sleep(0.08)
keyev(s, 0xFF0D, False)
print('return sent', flush=True)

time.sleep(2)
s.close()
print('done', flush=True)
