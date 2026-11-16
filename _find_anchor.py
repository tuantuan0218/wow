# -*- coding: utf-8 -*-
"""全显示器扫描品红 CAL 锚的新位置(用户拖拽后)。"""
import numpy as np
import mss

with mss.mss() as s:
    print('monitors:', [(m['left'], m['top'], m['width'], m['height'])
                         for m in s.monitors])
    for i, m in enumerate(s.monitors[1:], 1):
        img = np.array(s.grab(m))[:, :, :3]
        b, g, r = (img[:, :, j].astype(int) for j in range(3))
        mag = (r > 200) & (b > 200) & (g < 80)
        n = int(mag.sum())
        if n > 50:
            ys, xs = np.where(mag)
            ax = m['left'] + int(xs.min())
            ay = m['top'] + int(ys.min())
            print('monitor%d: %dpx 锚左上 x=%d y=%d (局部 %d,%d)'
                  % (i, n, ax, ay, xs.min(), ys.min()))
        else:
            print('monitor%d: %dpx' % (i, n))
