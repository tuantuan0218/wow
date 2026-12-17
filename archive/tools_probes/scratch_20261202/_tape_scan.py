"""bp_tape.jsonl 快速分析（临时工具，样本定案后归档）。"""
import json
import sys

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
print('total', len(rows))
idx = [i for i, r in enumerate(rows) if r.get('dotsecs') and r['dotsecs'] != '000000']
print('nonzero ledger frames:', len(idx))
for i in idx:
    r = rows[i]
    print(f"  [{i}] gt={r['gt']:.1f} dot={r['dotsecs']} next={r['next']} "
          f"combat={r['combat']} ht={r['has_target']} tf={r['tfilter']} tseen={r['tseen']!r}")
if idx:
    print('--- context around pulse ---')
    for i in range(max(0, idx[0] - 4), min(len(rows), idx[-1] + 5)):
        r = rows[i]
        print(f"  [{i}] gt={r['gt']:.1f} dot={r['dotsecs']} combat={r['combat']} "
              f"ht={r['has_target']} tf={r['tfilter']} tseen={r['tseen']!r} "
              f"mana={r['mana']:.0f} hp={r['hp']:.0f}")
# has_target=true 区间的 tfilter/tseen 分布
ht = [r for r in rows if r.get('has_target')]
print('--- has_target frames:', len(ht))
from collections import Counter
print(Counter((r['tfilter'], str(r['tseen'])[:30]) for r in ht))
