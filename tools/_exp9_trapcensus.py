# -*- coding: utf-8 -*-
# _exp9_trapcensus.py — trap 判据普查：gt 全部 C 闭包按 pdata 边界扫 div/idiv，
# 统计 OK / NO-GO 比例与命中数分布（评估判据是否过严）
import ctypes, struct, sys, json, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wowtap_precheck import Proc, load_pdata, find_func_range, scan_body

PID = int(sys.argv[1])
proc = Proc(PID)
ranges = load_pdata()
L = proc.find_L()
assert L, 'L 未找到'
print(f'BASE={proc.BASE:#x} L={L:#x} pdata={len(ranges)}')

# 收集 gt 全部 C 闭包
entries = []
seen = set()
for tname, tbl in proc.tables(L):
    node = proc.q(tbl, 0x28)
    if not (0x100000000 < node < 0x800000000000):
        continue
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = proc.q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if proc.b1(kptr + 0x10) not in (4, 20):
            continue
        if proc.b1(nk + 8) != 6:
            continue
        v = proc.q(nk, 0)
        if v in seen:
            continue
        if proc.b1(v + 0x10) != 6 or proc.b1(v + 0x12) != 1:
            continue
        seen.add(v)
        nm = proc.rd(kptr + 0x20, 32).split(b'\x00')[0].decode('utf-8', 'replace')
        entries.append((nm, v, proc.q(v, 0x30)))
print(f'gt C 闭包（去重）: {len(entries)}')

ok, nog, nobound = [], [], []
for nm, v, cf in entries:
    if not (proc.BASE < cf < proc.BASE + 0x10000000):
        continue
    rng, hits = scan_body(proc, cf, ranges)
    if not rng:
        nobound.append((nm, cf))
        continue
    (ok if not hits else nog).append((nm, cf, len(hits), rng[1] - rng[0]))

print(f'\n=== 判据分布 ===')
print(f'OK（体内无 div/idiv）   : {len(ok)}')
print(f'NO-GO（体内有 div/idiv）: {len(nog)}')
print(f'无 pdata 边界           : {len(nobound)}（保守应判危险）')

html = len(ok) + len(nog)
if html:
    print(f'有边界者中 OK 占比: {len(ok)/html*100:.1f}%')

print(f'\n--- OK 样本（前 30，这些可安全直调）---')
for nm, cf, n, sz in ok[:30]:
    print(f'  {nm:34s} rva={cf - proc.BASE:#010x} size={sz:#06x}')

print(f'\n--- NO-GO 中命中数最少的 20（可能是误判：单处 div 未必是 trap）---')
for nm, cf, n, sz in sorted(nog, key=lambda x: x[2])[:20]:
    print(f'  {nm:34s} rva={cf - proc.BASE:#010x} div命中={n} size={sz:#06x}')

print(f'\n--- NO-GO 命中数最多的 10（确证混淆/繁重函数）---')
for nm, cf, n, sz in sorted(nog, key=lambda x: -x[2])[:10]:
    print(f'  {nm:34s} rva={cf - proc.BASE:#010x} div命中={n} size={sz:#06x}')
