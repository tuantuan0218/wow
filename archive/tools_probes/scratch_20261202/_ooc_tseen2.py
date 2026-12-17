"""定位 tseen 非空的 OOC 帧：分段、目标旗标、账。"""
import json
from collections import Counter

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
hits = [r for r in rows if r.get('tseen')
        and not any('ERR' in n for n in r['tseen'])]
print('OOC/战斗 tseen 非ERR帧:', len(hits))
c = Counter()
for r in hits:
    for n in r['tseen']:
        c[n] += 1
print('名字 top15:', c.most_common(15))
print('combat 分布:', Counter(r.get('combat') for r in hits))
print('dotsecs 非零帧:', sum(1 for r in hits
                          if r.get('dotsecs') not in (None, '000000')))

# 只看账非零的（DoT 真在身的窗口）
nz = [r for r in hits if r.get('dotsecs') not in (None, '000000')]
print('\n=== tseen非空 且 账非零 的帧:', len(nz), '===')
for r in nz[:20]:
    print({k: r.get(k) for k in ('gt', 'combat', 'has_target', 'tfilter',
                                 'tseen', 'tgtdots', 'dotsecs',
                                 'atk', 'enm', 'frd')})
