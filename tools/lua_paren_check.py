# -*- coding: utf-8 -*-
"""lua_paren_check.py — Lua 括号配对粗校验（剥注释/字符串后计数）。

为什么存在：直接对全文件 regex 计数会把注释/字符串里的括号算进去
（PixelBridge.lua:455 的注释里就有 "1开2闭"），产生假 MISMATCH。
本脚本先剥 --[[ ]] 块注释、-- 行注释、引号字符串，再数 ()/{}。

用法：python lua_paren_check.py file1.lua file2.lua ...
"""
import re
import sys


def check(path):
    src = open(path, encoding='utf-8').read()
    s = re.sub(r'--\[\[.*?\]\]', '', src, flags=re.S)      # 块注释
    lines = []
    for ln in s.split('\n'):
        i = ln.find('--')
        lines.append(ln[:i] if i >= 0 else ln)             # 行注释
    s = '\n'.join(lines)
    s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', s)              # 双引号串
    s = re.sub(r"'(?:[^'\\]|\\.)*'", "''", s)              # 单引号串
    o, c = s.count('('), s.count(')')
    ob, cb = s.count('{'), s.count('}')
    ok = (o == c and ob == cb)
    return ok, o, c, ob, cb


if __name__ == '__main__':
    bad = 0
    for f in sys.argv[1:]:
        ok, o, c, ob, cb = check(f)
        name = f.replace('\\', '/').split('/')[-1]
        print('%-28s ()=%d/%d  {}=%d/%d  %s'
              % (name, o, c, ob, cb, 'OK' if ok else 'MISMATCH'))
        if not ok:
            bad += 1
    sys.exit(1 if bad else 0)
