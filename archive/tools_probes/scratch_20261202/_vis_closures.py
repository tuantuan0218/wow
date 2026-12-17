# -*- coding: utf-8 -*-
# 查询可视化 API 闭包：OpenAllBags / ToggleCharacter / ToggleBag / CloseAllWindows
# 用法: python _vis_closures.py <pid>
import sys

PID = int(sys.argv[1])
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os
TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flash_tap.py')
src = open(TOOL, encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
exec(head, ns)
ns['L'] = ns['find_L']()

for name in (b'OpenAllBags', b'ToggleCharacter', b'CloseAllWindows', b'ToggleBag',
             b'CastSpellByID', b'IsSpellKnown', b'SitStandOrDescendStart', b'UseAction'):
    cands = ns['walk_gt_all'](name)
    for v, cf in cands:
        print(f'{name.decode():20s} closure={v:#x} cf_rva={cf - ns["BASE"]:#x}')
