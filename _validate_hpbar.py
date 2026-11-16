# -*- coding: utf-8 -*-
"""血条↔TGTHP格 交叉验证:同帧读血条宽度+色块解码,验证比例一致。

运行期间 auto 正常打怪。输出 _hpbar_val.txt 每行:
  t | bar1(玩家) bar2(目标) bar3 | tgthp tgthpmax hp hpmax | note
"""
import sys, time
sys.path.insert(0, r'D:\tdsh\wow')
import numpy as np
import pixelbridge as pb

OUT = r'D:\tdsh\wow\_hpbar_val.txt'
open(OUT, 'w').close()

BAR_ROWS = (90, 135, 180)   # 三条血条的采样 y(全帧坐标)
X0, X1 = 44, 415            # 血条 x 范围(含边框)

def bar_width(img, y):
    r = img[y, :, 0].astype(int)
    g = img[y, :, 1].astype(int)
    b = img[y, :, 2].astype(int)
    red = (r > 140) & (g < 120) & (b < 120)
    green = (g > 120) & (r < 130) & (b < 130)
    m = red | green
    xs = np.where(m[X0:X1])[0]
    if len(xs) < 20:
        return None
    return int(xs.max() - xs.min() + 1)

t0 = time.time()
while True:
    try:
        img = pb.grab_full()
        w = [bar_width(img, y) for y in BAR_ROWS]
        vals, note = pb.decode_screen(pb.grab())
        thp = vals.get('tgthp') if vals else None
        tmax = vals.get('tgthpmax') if vals else None
        hp = vals.get('hp') if vals else None
        hmax = vals.get('hpmax') if vals else None
        with open(OUT, 'a') as f:
            f.write(f'{time.time()-t0:6.1f} | bar={w} | tgthp={thp} '
                    f'tgthpmax={tmax} hp={hp} hpmax={hmax} | {note}\n')
    except Exception as e:
        with open(OUT, 'a') as f:
            f.write(f'ERR {e}\n')
    time.sleep(2.0)
