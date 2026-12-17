# -*- coding: utf-8 -*-
# _sec_gate_check.py — 读门1安全标志 [L+0xE0]+0 的当前值
import sys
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

# 门1: [L+0xE0] 是安全上下文指针 sec，门 = [sec+0]
sec = ns['q'](L + 0xE0)
print(f'[L+0xE0] sec = {sec:#x}')
if sec:
    v = ns['q'](sec)
    print(f'[sec+0] = {v:#x}')
    print('门1: ' + ('置位（受保护函数静默 bail）' if v != 0 else '清零（可施法）'))

# 顺带采样 4 个 lua_State 是否共享同一指针（交接提到 G->rootgc 下 4 个 L 共享）
G = ns['q'](L + 0x38)
print(f'G = {G:#x}')
