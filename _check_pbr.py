# -*- coding: utf-8 -*-
"""检查 PBRotate SV:构建版本/hist 最后决策。"""
import re
sv = open(r'D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\PBRotate.lua',
          encoding='utf-8', errors='replace').read()
m = re.search(r'PBRBuild[^,\n]*', sv)
print('PBRBuild:', m.group(0)[:120] if m else 'not found')
# hist 最后几条
h = re.findall(r'\["k"\] = "([^"]+)", \["v"\] = "([^"]*)"', sv)
for k, v in h[-15:]:
    print(' ', k, '=', v[:60])
