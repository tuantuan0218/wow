#!/usr/bin/env python3
# vnc_clicklog.py — 点击带精确时间戳，供日志对齐
import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
import vnc_quick as v
s, w, h = v.connect(60)
print('CLICK_TS', time.strftime('%H:%M:%S.%f')[:-3])
v.click(s, 1490, 1445)
print('CLICK_DONE', time.strftime('%H:%M:%S.%f')[:-3])
time.sleep(1)
s.close()
