#!/usr/bin/env python3
# air_shot.py — 在艾尔 VNC 全屏抓图（分块 960x600 拼接 -> 缩放保存）
# 用法: python tools/air_shot.py out.png [scale=0.5]
import os, sys, importlib.util
from PIL import Image

spec = importlib.util.spec_from_file_location('vnc_air', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vnc_air.py'))
va = importlib.util.module_from_spec(spec); spec.loader.exec_module(va)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else r'D:\tdsh\wow\_tmp_gui\air_full.png'
    scale = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    sock, sw, sh = va.connect()
    try:
        big = Image.new('RGB', (sw, sh))
        TW, TH = 960, 600
        y = 0
        while y < sh:
            x = 0
            while x < sw:
                w = min(TW, sw - x); h = min(TH, sh - y)
                tmp = out + '.tile.png'
                va.grab_png(sock, x, y, w, h, tmp, screen_size=(sw, sh))
                try:
                    big.paste(Image.open(tmp), (x, y))
                except Exception as e:
                    print(f'tile ({x},{y}) fail: {e}', flush=True)
                x += w
            y += h
        if scale != 1.0:
            big = big.resize((int(sw * scale), int(sh * scale)), Image.LANCZOS)
        big.save(out)
        print('saved', out, big.size, flush=True)
    finally:
        sock.close()

if __name__ == '__main__':
    main()
