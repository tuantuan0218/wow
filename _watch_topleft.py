# -*- coding: utf-8 -*-
"""常驻采样:左上角官方 UI 区域,每 2s 存一帧 + 变化检测。

抓区:x 0-600, y 23-303(窗口顶起 280px)。变化时才写盘,省空间。
输出:_watch/ 目录,帧名 f{n}.png;stdout 打变化摘要。
"""
import sys, time, os
from PIL import Image as PImage
sys.path.insert(0, r'D:\tdsh\wow')
import numpy as np
import pixelbridge as pb

OUT = r'D:\tdsh\wow\_watch'
os.makedirs(OUT, exist_ok=True)
prev = None
n = 0
t_end = time.time() + 300
while time.time() < t_end:
    try:
        img = pb.grab_full()
        crop = img[23:303, 0:600]
        small = crop[::4, ::4].astype(np.int16)
        if prev is None or np.abs(small - prev).mean() > 2.0:
            n += 1
            PImage.fromarray(crop[:, :, ::-1].astype('uint8')).save(f'{OUT}/f{n:03d}.png')
            prev = small
            print(f'f{n:03d} saved (diff)')
    except Exception as e:
        print('err', e)
    time.sleep(2.0)
print('done', n, 'frames')

