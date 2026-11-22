# -*- coding: utf-8 -*-
# screen_scan.py - mss 桌面抓屏 + 像素分析 + tesseract OCR
import mss, numpy as np
from PIL import Image
import pytesseract, sys

with mss.mss() as sct:
    mon = sct.monitors[1]  # 主屏
    shot = np.asarray(sct.grab(mon))[:, :, :3]  # BGRA->RGB
    im = Image.fromarray(shot)
    im.save(r"D:\tdsh\wow\tools\mss_full.png")
    h, w = shot.shape[:2]
    print(f"screen {w}x{h}")

# 1) 整体颜色统计
q = shot.reshape(-1, 3).astype(int)
print("mean", q.mean(0).round(1), "std", q.std(0).round(1))
dark = (q.max(1) < 30).mean().round(3)
bright = (q.max(1) > 200).mean().round(3)
print(f"dark_frac={dark} bright_frac={bright}")

# 2) 血条检测：底部中央条带找红/绿 健康条
bottom = shot[h-260:h-120, w//2-350:w//2+350]
R, G, B = bottom[:, :, 0].astype(int), bottom[:, :, 1].astype(int), bottom[:, :, 2].astype(int)
red = ((R > 120) & (G < 90) & (B < 90)).sum()
green = ((G > 120) & (R < 90) & (B < 90)).sum()
print(f"bottom-strip healthbar red_px={red} green_px={green}")

# 3) 黄色技能条（动作条底）
for frac, tag in ((0.6, "act_bar"), (0.5, "mid2")):
    strip = shot[int(h*frac):int(h*frac)+140, :]
    R2, G2 = strip[:, :, 0].astype(int), strip[:, :, 1].astype(int)
    yellow = ((R2 > 120) & (G2 > 100) & (abs(R2.astype(int)-G2.astype(int)) < 60)).sum()
    print(f"{tag} yellow_px={yellow}")

# 4) OCR 全屏（取文本，判断界面类型）
try:
    txt = pytesseract.image_to_string(im, lang="chi_sim+eng", config="--psm 11") if False else \
          pytesseract.image_to_string(im, lang="eng", config="--psm 11")
    lines = [l.strip() for l in txt.splitlines() if l.strip()]
    print(f"=== OCR {len(lines)} lines ===")
    for l in lines[:40]:
        print("  ", l[:90])
except Exception as e:
    print("OCR fail:", e)