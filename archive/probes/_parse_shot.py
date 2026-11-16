# 解析用户截图里的 PixelBridge 网格，重点看痛真值格
import pixelbridge as pb, numpy as np, cv2

img = cv2.imread('_shot.png')
print('size:', img.shape)
rgb = np.ascontiguousarray(img[:, :, ::-1].copy())
vals, note = pb.decode_screen(rgb)
for k in sorted(vals):
    print(k, '=', vals[k])
print('note:', note)
