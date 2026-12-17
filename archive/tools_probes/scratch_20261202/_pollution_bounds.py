"""污染行边界确认：dotsecs 写成 v12|... 的帧范围，及 parse_dotsecs 容错。"""
import json
import sys

sys.path.insert(0, r'D:\tdsh\wow')
sys.path.insert(0, r'D:\tdsh\wow\tools')
from pixelbridge import parse_dotsecs

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
bad = [r for r in rows if isinstance(r.get('dotsecs'), str)
       and r['dotsecs'].startswith('v12')]
print('污染行数:', len(bad))
if bad:
    print('wall 范围: %.1f - %.1f' % (bad[0]['wall_ts'], bad[-1]['wall_ts']))
    print('gt 范围: %.1f - %.1f' % (bad[0]['gt'] or 0, bad[-1]['gt'] or 0))
    print('示例 dotsecs:', bad[0]['dotsecs'][:70])
    print('parse_dotsecs(污染串) =', parse_dotsecs(bad[0]['dotsecs']))
    # 索引位置
    idx = [i for i, r in enumerate(rows) if r in bad]
    print('行号范围:', idx[0], '-', idx[-1], ' (总', len(rows), ')')
print('parse_dotsecs("162023") =', parse_dotsecs('162023'))
print('parse_dotsecs("000000") =', parse_dotsecs('000000'))
