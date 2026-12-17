"""OOC 窗口 tseen 检索：是否有任何一步读到过非空名字（含玩家光环）。"""
import json
import time
from collections import Counter

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
now = time.time()
recent = [r for r in rows if now - r.get('wall_ts', 0) < 3000]
ooc_ht = [r for r in recent if r.get('combat') is False and r.get('has_target')]
print('OOC+有目标 帧数:', len(ooc_ht))
print('tfilter 分布:', Counter(r.get('tfilter') for r in ooc_ht))
print('tseen 非空帧:', sum(1 for r in ooc_ht if r.get('tseen')))
c = Counter()
for r in ooc_ht:
    for n in (r.get('tseen') or []):
        c[n] += 1
print('OOC 下 tseen 名字分布:', dict(c))
print('atk 分布:', Counter(r.get('atk') for r in ooc_ht))
print('enm 分布:', Counter(r.get('enm') for r in ooc_ht))
