# -*- coding: utf-8 -*-
# _addon_loaded_check.py — 检查 FlashTapDriver 是否真的加载（查全局 SLASH_FLASHTAPDRIVER1 / FlashTapDriverDB）
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = sys.argv[1]

src = open('flash_tap.py', encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
sys.argv = ['flash_tap.py', PID, 'scan']
exec(head, ns)
L = ns['find_L']()
ns['L'] = L
print(f'L = {L:#x}')

names = [b'SLASH_FLASHTAPDRIVER1', b'FlashTapDriverDB', b'SLASH_PIXELBRIDGE1',
         b'PixelBridgeDB', b'PBRNextSpellID', b'HPProbeDB']
for n in names:
    got = ns['walk_gt_all'](n)
    print(f'{n.decode():26s} {len(got)}')

# 也看看 gt 里有多少条目（总量对比）
gt_all = ns['walk_gt_all'](b'')
print(f'\n全表扫描（空前缀）命中: {len(gt_all)}')