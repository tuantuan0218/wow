"""切 OOC 窗口（账非零 + combat=False）并打印前后上下文。"""
import json
import time

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
now = time.time()
recent = [r for r in rows if now - r.get('wall_ts', 0) < 800]
nz = [r for r in recent if r.get('dotsecs') not in (None, '000000')]
ooc = [r for r in nz if r.get('combat') is False]
print('账非零', len(nz), 'OOC帧', len(ooc))

if ooc:
    segs, cur = [], [ooc[0]]
    for a, b in zip(ooc, ooc[1:]):
        if b['gt'] - a['gt'] > 2:
            segs.append(cur)
            cur = [b]
        else:
            cur.append(b)
    segs.append(cur)
    for s in segs:
        dur = s[-1]['gt'] - s[0]['gt']
        print('--- 区间 gt %.1f-%.1f (%.1fs, %d帧) dot首%s 末%s ---'
              % (s[0]['gt'], s[-1]['gt'], dur, len(s),
                 s[0]['dotsecs'], s[-1]['dotsecs']))
        i0 = recent.index(s[0])
        i1 = recent.index(s[-1])
        for r in recent[max(0, i0 - 3):i1 + 4]:
            print('  ', {k: r.get(k) for k in
                         ('gt', 'combat', 'has_target', 'tfilter', 'tseen',
                          'dotsecs', 'atk', 'enm', 'frd')})
