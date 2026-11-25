# -*- coding: utf-8 -*-
# _lua_activity_check.py — 检查 Lua VM 是否还有活动（top/ci 变化 + 帧计数）
import sys, struct, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = sys.argv[1]
src = open('flash_tap.py', encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
sys.argv = ['flash_tap.py', PID, 'scan']
exec(head, ns)
L = ns['find_L']()
ns['L'] = L
q, rd = ns['q'], ns['rd']
print(f'L={L:#x}')

def snap():
    top = q(L + 0x28)
    base = q(L + 0x30)
    ci = q(L + 0x40)
    G = q(L + 0x38)
    sec = q(L + 0xE0)
    secv = q(sec) if sec else None
    ci_func = q(ci + 8) if ci else None
    return top, base, ci, G, secv, ci_func

print('采样 8 次（间隔 0.5s）：')
for i in range(8):
    t, b, c, g, sv, cf = snap()
    print(f'  [{i}] top={t:#x} base={b:#x} ci={c:#x} ci.func={cf!r} sec={sv!r}')
    time.sleep(0.5)

# 完整 gt 遍历一遍，看总条目
allnodes = ns['walk_gt_all'](b'')
print(f'gt 单字符前缀 "": {len(allnodes)}')