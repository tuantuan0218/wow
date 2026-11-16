# -*- coding: utf-8 -*-
import numpy as np
import mss

with mss.mss() as s:
    for idx in range(1, len(s.monitors)):
        m = s.monitors[idx]
        try:
            img = np.array(s.grab(m))[:, :, :3]
            b, g, r = (img[:, :, j].astype(int) for j in range(3))
            mag = (r > 200) & (b > 200) & (g < 80)
            n = int(mag.sum())
            loc = ''
            if n > 100:
                ys, xs = np.where(mag)
                loc = ' 锚x=%d y=%d' % (m['left'] + xs.min(),
                                        m['top'] + ys.min())
            print('monitors[%d] %s,%s %sx%s: %dpx%s'
                  % (idx, m['left'], m['top'], m['width'], m['height'],
                     n, loc))
        except Exception as e:
            print('monitors[%d]: ERR %s' % (idx, e))
