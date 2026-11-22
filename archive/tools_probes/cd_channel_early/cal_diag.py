# -*- coding: utf-8 -*-
"""CAL_MISSING 三分诊断：遮挡/抓取管线 vs 网格不可见(hide/未加载) vs CAL 特有。

逐格独有背景色全屏普查（PrintWindow + mss 双管线）：
- 全部格色为 0 → 整块网格不可见（/pixelbridge hide 或旧版未含新格 → reload）
- 品红 0 但其它格色在 → CAL 特有问题
- PrintWindow 有而 mss 无 → 抓取管线差异（遮挡/分层窗口）
"""
import sys
sys.path.insert(0, r"D:\tdsh\wow")
import numpy as np
from capture_wow import capture
from PIL import Image

COLORS = {
    "CAL品红": (255, 0, 255),
    "HP红": (200, 30, 30),
    "HPMAX绿": (30, 200, 30),
    "COMBAT黑": (25, 25, 25),
    "TGTEXIST绿": (60, 190, 60),
    "SKILLMASK蓝": (40, 120, 200),
    "TGTHP紫": (160, 40, 220),
    "DOTSECS橙": (190, 120, 30),
    "CDMUX青": (30, 160, 160),
    "SWDCD橄榄": (150, 150, 30),
    "TGTHASH紫2": (120, 60, 180),
}


def census(img, tag):
    print(f"--- {tag} ({img.shape[1]}x{img.shape[0]}) ---")
    total = 0
    for name, (r, g, b) in COLORS.items():
        m = (np.abs(img[:, :, 0].astype(int) - r) < 20) & \
            (np.abs(img[:, :, 1].astype(int) - g) < 20) & \
            (np.abs(img[:, :, 2].astype(int) - b) < 20)
        n = int(m.sum())
        total += n
        if n:
            ys, xs = np.where(m)
            print(f"  {name}: {n}px  x[{xs.min()},{xs.max()}] y[{ys.min()},{ys.max()}]")
        else:
            print(f"  {name}: 0")
    return total


ok = capture(r"D:\tdsh\wow\tmp_cal_diag.bmp")
if not ok:
    print("[FAIL] PrintWindow 截屏失败")
    sys.exit(1)
img_pw = np.array(Image.open(r"D:\tdsh\wow\tmp_cal_diag.bmp").convert("RGB"))
t_pw = census(img_pw, "PrintWindow")

try:
    from pixelbridge import grab
    img_mss = grab()
    t_mss = census(np.asarray(img_mss), "mss(grab)")
except Exception as e:
    t_mss = -1
    print(f"mss 抓帧失败: {e}")

print("\n=== 判定 ===")
if t_pw == 0 and t_mss == 0:
    print("所有格色全 0（双管线）→ 整块网格不可见：/pixelbridge hide 生效或"
          "内存版本未渲染网格 → 需要用户 /reload（顺带装载 09:15 mux 修复版）")
elif t_pw == 0 and t_mss > 0:
    print("mss 有格色而 PrintWindow 无 → 抓取管线差异（遮挡/分层），按 mss 为准")
elif t_pw > 0 and t_mss == 0:
    print("PrintWindow 有格色而 mss 无 → mss 抓屏区域/坐标漂移，查 grab() 的 "
          "PB_OFF_RIGHT/窗口 rect 假设")
else:
    print("两管线均有格色 → CAL 特有问题（查 CAL 格文本/颜色）")
