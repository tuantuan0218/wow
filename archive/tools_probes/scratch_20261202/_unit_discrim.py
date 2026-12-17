"""判别 unit 参数：找『明显只能存在于怪身上』的 debuff 帧。
破甲攻击(战士破甲)/挫志怒吼(战士)/致命毒药(盗贼)/重伤锁喉/毒蛇钉刺(猎人)
若这些出现在 tseen，说明读到的是『某个怪』——但是谁的怪？
关键：同时看 tgtdots 是否有痛（若痛在身而 tseen 无痛 → 读的不是你的痛目标）。
"""
import json
from collections import Counter

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
WARRIOR = {'破甲攻击', '挫志怒吼', '重伤锁喉', '撕裂', '雷霆一击'}
ROGUE = {'致命毒药', '致伤毒药', '锁喉', '割裂'}
HUNTER = {'毒蛇钉刺', '猎人印记', '震荡射击'}

def seg(rs, gap=3.0):
    out = []
    if not rs:
        return out
    cur = [rs[0]]
    for a, b in zip(rs, rs[1:]):
        if b['gt'] - a['gt'] > gap:
            out.append(cur)
            cur = [b]
        else:
            cur.append(b)
    out.append(cur)
    return out

for tag, names in (('战士', WARRIOR), ('盗贼', ROGUE), ('猎人', HUNTER)):
    hits = [r for r in rows if r.get('tseen')
            and any(n in names for n in r['tseen'])]
    print(f'=== {tag} debuff 帧: {len(hits)} ===')
    for s in seg(hits)[:3]:
        names_seen = sorted({n for r in s for n in r['tseen']})
        dots = [bool(r['tgtdots'].get('589')) if r.get('tgtdots') else None
                for r in s]
        print('  gt %.1f-%.1f (%d帧) combat=%s ht=%s'
              % (s[0]['gt'], s[-1]['gt'], len(s),
                 s[0].get('combat'), s[0].get('has_target')))
        print('    names=%s' % names_seen)
        print('    tgtdots[589]=%s dotsecs=%s atk=%s enm=%s'
              % (dots[:3], [r.get('dotsecs') for r in s[:3]],
                 s[0].get('atk'), s[0].get('enm')))
