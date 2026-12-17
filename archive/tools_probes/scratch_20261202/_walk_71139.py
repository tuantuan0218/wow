# -*- coding: utf-8 -*-
# 用已验证的 wowtap_precheck.Proc.walk，喂 find_l2 的新 L，跑对照键实验
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from wowtap_precheck import Proc

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 22496
L = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x271d2c44208

p = Proc(PID)
print(f'BASE={p.BASE:#x}')
tabs = p.tables(L)
print('tables:', [(n, hex(t)) for n, t in tabs])

names = [b'print', b'strfind', b'CastSpellByID', b'RunScript', b'UnitHealth', b'GetTime']
found = p.walk(L, names)
for n in names:
    lst = found.get(n)
    if lst:
        for tname, clo, cfv in lst:
            print(f'{n.decode():<16} -> [{tname}] clo={clo:#x} cf={cfv:#x} rva={cfv - p.BASE:#x}')
    else:
        print(f'{n.decode():<16} -> MISS')
