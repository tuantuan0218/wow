# 用解码模板逐字符匹配：先看 _decode_crop 怎么切字符
import pixelbridge as pb, numpy as np, cv2

img = cv2.imread('_shot.png')
rgb = np.ascontiguousarray(img[:, :, ::-1].copy())
cal = pb.find_cell(rgb, dict(pb.CELLS)['CAL'])
x0, y0, x1, y1 = cal
h = y1 - y0
scale = (x1 - x0) / float(pb.CELL_W)
pitch_x = (pb.CELL_W + pb.CELL_GAP) * scale
pitch_y = (pb.CELL_H + pb.CELL_GAP) * scale
r, c = pb.SLOTS['PBRTGTPAIN']
px = int(round(x0 + c * pitch_x))
py = int(round(y0 + r * pitch_y))
crop = rgb[py:py + h, px:px + (x1 - x0)]

# 直接调 pb 自己的解码，看能否出值
v = pb._decode_crop(crop, pb.build_templates(rgb, cal_box=cal), False)
print('decoded:', repr(v))
# 布尔格试试
v2 = pb._decode_crop(crop, pb.build_templates(rgb, cal_box=cal), True)
print('decoded bool:', repr(v2))
