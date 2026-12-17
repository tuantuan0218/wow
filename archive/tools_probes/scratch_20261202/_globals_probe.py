# -*- coding: utf-8 -*-
# _globals_probe.py — 多表走查全局名（l_gt + registry[1]/[2]）
#
# 为什么：flash_tap.py 的 walk_gt_all 只走 L+0x90 的 l_gt，_addon_loaded_check.py
# 复用它 → 全 0 命中，误判「插件未加载」。wowtap_precheck.py 的 Proc.walk 走三张表
# 才能查到 CastSpellByID。此脚本统一用多表口径，避免再次误判。
#
# 用法: python _globals_probe.py <pid> [name1 name2 ...]
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from wowtap_precheck import Proc

DEFAULT = [
    'FlashTapDriverDB', 'SLASH_FLASHTAPDRIVER1',
    'PixelBridgeDB', 'SLASH_PIXELBRIDGE1',
    'PBRNextSpellID', 'PBRDotSecs', 'PB_SKILL_MAP',
    'PBRotateDB', 'PBRDotState',
]

pid = int(sys.argv[1])
names = sys.argv[2:] or DEFAULT
proc = Proc(pid)
L = proc.find_L()
print(f'BASE={proc.BASE:#x}  L={L:#x}')
assert L, 'L 未找到（角色未进世界）'

tabs = proc.tables(L)
print('三张表:')
for tn, tv in tabs:
    print(f'  {tn:14s} {tv:#x}')

found = proc.walk(L, [n.encode() for n in names])
for n in names:
    lst = found.get(n) or []
    if not lst:
        print(f'{n:24s} ×0')
        continue
    for table, clo, cf in lst:
        print(f'{n:24s} {table:12s} clo={clo:#x} cf={cf:#x} (rva {cf - proc.BASE:#x})')
