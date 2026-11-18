# -*- coding: utf-8 -*-
"""解析并行会话探针 SV 的 log 数组：提取带目标的名字采样 + 全部 nameP 状态。"""
import json
import re
import sys
from pathlib import Path

p = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
         r"\SavedVariables\PBProbeCD.lua")
text = p.read_text(encoding="utf-8", errors="replace")

# log 数组：逐条切（每条以 { 开头 } 结尾，无嵌套 dict 冲突风险低，用括号配对）
i = text.index('["log"] = {')
j = text.index('["perf"]')          # log 之后的下一个顶级键（按文件顺序验证）
seg = text[i:j]

# 简单括号配对提取每条
entries = []
depth = 0
start = None
for k, ch in enumerate(seg):
    if ch == '{':
        if depth == 0:
            start = k
        depth += 1
    elif ch == '}':
        depth -= 1
        if depth == 0 and start is not None:
            entries.append(seg[start:k + 1])
            start = None

print(f'log 条数: {len(entries)}')


def fields(block):
    out = {}
    for m in re.finditer(r'\["(\w+)"\] = ("[^"]*"|[\w.]+)', block):
        v = m.group(2).strip('"')
        out[m.group(1)] = v
    return out


named = 0
for e in entries:
    f = fields(e)
    if f.get('k') == 'nameP':
        un = f.get('unitName', '?')
        gu = f.get('getUnitName', '?')
        idp = f.get('idP', '?')
        cb = f.get('combat', '?')
        t = f.get('t', '?')
        if un not in ('nil', '?', 'SEC'):
            named += 1
            print(f'[{t}] combat={cb} unitName={un!r} getUnitName={gu!r} idP={idp}')
        elif un == 'SEC' or 'SEC' in str(f):
            print(f'[{t}] combat={cb} unitName=SEC idP={idp} (机密!)')
    elif f.get('k') == 'nameC':
        un = f.get('unitName', '?')
        print(f'[nameC {f.get("t","?")}] combat={f.get("combat","?")} '
              f'unitName={un!r} idP={f.get("idP","?")}')
print(f'\n带明文名字的采样: {named}')
