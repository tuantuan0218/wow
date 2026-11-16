# -*- coding: utf-8 -*-
"""host 位置统一:主定义 + /pixelbridge show 恢复点,都改到 UI 右侧。"""
FN = r'D:\tdsh\wow\game_addons\PixelBridge\PixelBridge.lua'
lines = open(FN, encoding='utf-8').read().splitlines()
out = []
i = 0
while i < len(lines):
    l = lines[i]
    if 'host:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 4, 230)' in l:
        out.append('host:SetPoint("RIGHT", UIParent, "RIGHT", -8, 0)')
        # 跳过紧接着的两行旧注释
        j = i + 1
        skipped = 0
        while j < len(lines) and skipped < 2 and lines[j].strip().startswith('--'):
            j += 1
            skipped += 1
        i = j
        continue
    out.append(l)
    i += 1
open(FN, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('host 位置已统一为 RIGHT -8,0')
