#!/usr/bin/env python3
# mac_autoclick — VNC 连上后: 抓屏存图(人工/上级判读), 并在常见按钮位尝试点击
from vncdotool import api
import time, sys
c=api.connect('192.168.1.12::5900', password="kl;'", timeout=90)
print('connected', flush=True)
time.sleep(3)
for i in range(6):
    try:
        c.captureScreen(rf'D:\tdsh\mac_screen_{i}.png', timeout=60)
        print('captured', i, flush=True)
        break
    except Exception as e:
        print('retry', i, type(e).__name__, flush=True); time.sleep(5)
# 保存后等待指令(进程退出, 由看图决定点击坐标)
