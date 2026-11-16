# 209 个青像素在 y 566-843 —— 看看是探针青块还是游戏画面本身的颜色
# 探针应该在网格下方：网格 CAL 在 (35,35)-(147,74)，6行*26 = 156px 高
# 网格底约 y=74+5*26=204+... 具体: y0=35, 行高 26, 6 行 → 底 ~211
# 探针在 host 下方 134px → y ~ 169+134=~300？不对，重新算：
# host TOPLEFT ≈ (31, 31)。探针 = host + (208, 134) → (239, 165)。尺寸 64x22
# → 青块应在 x 239-303, y 165-187
import numpy as np, cv2

img = cv2.imread('_shot.png')
rgb = img[:, :, ::-1].astype(np.int16)
target = np.array([0, 230, 230])
mask = np.abs(rgb - target).max(axis=2) <= 40
# 只看 y<300 区域（网格附近）
top = mask[:300, :]
ys, xs = np.where(top)
print('cyan px in top region:', len(xs))
if len(xs):
    print('bbox: x', xs.min(), '-', xs.max(), ' y', ys.min(), '-', ys.max())
    # 探针格应为 64x22 满块 ≈ 1400 像素；209 个太小，可能不是探针
# 看看 y566-843 那坨是什么（可能是游戏场景的水/法术效果）
mid = mask[500:, :]
ys2, xs2 = np.where(mid)
if len(ys2):
    print('bottom cluster bbox: x', xs2.min(), '-', xs2.max(), ' y', ys2.min() + 500, '-', ys2.max() + 500)
