"""查 tseen 里出现『暗言术：痛』的 9 帧——这是唯一可能的真值锚点。"""
import json

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
hits = [r for r in rows if r.get('tseen')
        and any('痛' in n for n in r['tseen'])]
print('tseen 含痛的帧:', len(hits))
for r in hits:
    print({k: r.get(k) for k in ('gt', 'combat', 'has_target', 'tfilter',
                                 'tseen', 'tgtdots', 'dotsecs', 'atk', 'enm')})

# 对应上下文
if hits:
    i = rows.index(hits[0])
    print('\n=== 上下文 ===')
    for r in rows[max(0, i - 4):i + 5]:
        print({k: r.get(k) for k in ('gt', 'combat', 'has_target', 'tfilter',
                                     'tseen', 'tgtdots', 'dotsecs',
                                     'atk', 'enm')})
