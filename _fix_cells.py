# -*- coding: utf-8 -*-
"""删除 PixelBridge.lua 中旧 CELLS 残留(退役格定义 1424-1487 行)。"""
FN = r'D:\tdsh\wow\game_addons\PixelBridge\PixelBridge.lua'
lines = open(FN, encoding='utf-8').read().splitlines()
# 边界验证(0-indexed)
assert 'CASTING' in lines[1423], lines[1423]
assert lines[1486].strip() == '}', lines[1486]
del lines[1423:1487]
open(FN, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('旧残留已删, 新行数:', len(lines))
