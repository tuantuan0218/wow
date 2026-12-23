#!/usr/bin/env python3
# vnc_click_test.py — 控制实验：锁屏点击时钟区（避开密码框），看 displayIsAsleep 是否变化
import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
import vnc_quick as v

s, w, h = v.connect(60)
print(f'connected {w}x{h}')
# 连发 20 次点击在菜单栏时钟区（y=30，无输入框）
for i in range(20):
    v.click(s, 2700, 30)
    time.sleep(0.15)
    try:
        v.grab(s, w, h, 0, 0, 1, 1)
    except Exception:
        pass
# 再点屏幕中心
for i in range(10):
    v.click(s, 1440, 900)
    time.sleep(0.15)
s.close()
print('click test done')
