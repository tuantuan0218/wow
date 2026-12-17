# -*- coding: utf-8 -*-
# _globals_dump.py — 导出三张表的全部全局名（含类型），按关键字过滤
# 用法: python _globals_dump.py <pid> [keyword ...]
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from wowtap_precheck import Proc

TT = {0: 'nil', 1: 'bool', 2: 'lightud', 3: 'number', 4: 'string',
      5: 'table', 6: 'function', 7: 'userdata', 8: 'thread', 20: 'proto', 69: 'Cfunc?'}

pid = int(sys.argv[1])
kws = [k.lower() for k in sys.argv[2:]]

proc = Proc(pid)
L = proc.find_L()
print(f'BASE={proc.BASE:#x}  L={L:#x}')

total = 0
for tname, tbl in proc.tables(L):
    node = proc.q(tbl, 0x28)
    print(f'\n=== {tname} table={tbl:#x} node={node:#x} ===')
    if not (0x100000000 < node < 0x800000000000):
        print('  node 非法')
        continue
    n = 0
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = proc.q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if proc.b1(kptr + 0x10) not in (4, 20):
            continue
        nb = proc.rd(kptr + 0x20, 48).split(b'\x00')[0]
        try:
            nm = nb.decode('utf-8')
        except Exception:
            continue
        tt = proc.b1(nk, 8)
        var = proc.q(nk, 0)
        n += 1
        total += 1
        if kws and not any(k in nm.lower() for k in kws):
            continue
        extra = ''
        if tt == 3:
            extra = f" = {struct.unpack('<d', struct.pack('<Q', var))[0]!r}"
        elif tt == 4:
            extra = ' = "' + proc.rd(var + 0x20, 32).split(b'\x00')[0].decode('utf-8', 'replace') + '"'
        print(f'  [{i:5d}] {nm:36s} tt={tt:3d}({TT.get(tt, "?"):8s}) {var:#x}{extra}')
    print(f'  条目 {n}')
print(f'\n总条目 {total}')
