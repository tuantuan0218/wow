# -*- coding: utf-8 -*-
# _gprobe.py — 精确查一批全局名（pbread 精确走查，验证 walker 覆盖面）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import pbread

PID = int(sys.argv[1])
NAMES = sys.argv[2:]
gr = pbread.GlobalReader(PID, verbose=False)
print(f'BASE={gr.BASE:#x} L={gr.L:#x}')
for n in NAMES:
    hit = gr.node_of(n, refresh_on_miss=False)
    if hit:
        tname, nk, kptr = hit
        tt, v = gr.read(n)
        print(f'FOUND [{tname}] {n}  tt={tt}({pbread.TT.get(tt,"?")}) raw={v:#x}')
    else:
        print(f'MISS  {n}')
