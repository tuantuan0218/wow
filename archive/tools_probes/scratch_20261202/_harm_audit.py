"""OOC 窗口的 harm 列（PBRHarmCount = GetUnitAuras 全表）审查。

判定：
  harm>=1  → 全表通道 OOC 可读 → 修阶梯走 GetUnitAuras（产线脱战真值复活）
  harm==0  → 野怪 target OOC 全表也读 0 → row 4 加固
  harm=None→ 探针没读到（区分：v11 前 harm 列不存在 / 读取失败）
"""
import json
from collections import Counter

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]

# 只取含 harm 键的帧（harm 字段是新加的）
has_harm = [r for r in rows if 'harm' in r]
print('含 harm 键帧总数:', len(has_harm))

ooc_ht = [r for r in has_harm
          if r.get('combat') is False and r.get('has_target')]
print('OOC+有目标:', len(ooc_ht))
print('  harm 分布:', Counter(
    ('None' if r.get('harm') is None else ('0' if r['harm'] == 0 else '>=1'))
    for r in ooc_ht))
print('  账非零子集:', sum(1 for r in ooc_ht
                        if r.get('dotsecs') not in (None, '000000')))
print('  atk 分布:', Counter(r.get('atk') for r in ooc_ht))
print('  tfilter 分布:', Counter(r.get('tfilter') for r in ooc_ht))

print('\n=== harm>=1 的帧（若有，全表可读实锤）===')
hits = [r for r in ooc_ht if r.get('harm') and r['harm'] >= 1]
print('数量:', len(hits))
for r in hits[:15]:
    print({k: r.get(k) for k in ('gt', 'combat', 'has_target', 'tfilter',
                                 'tseen', 'tgtdots', 'dotsecs', 'harm',
                                 'atk', 'enm', 'frd', 'dead')})

print('\n=== 风筝三窗口 harm 实况 ===')
for lo, hi in ((18045, 18055), (18438, 18448), (18703, 18712)):
    seg = [r for r in has_harm if lo <= (r.get('gt') or 0) <= hi]
    print('gt %s-%s (%d帧):' % (lo, hi, len(seg)))
    for r in seg:
        print('   gt=%.1f combat=%s ht=%s tf=%s harm=%s dot=%s dead=%s atk=%s'
              % (r.get('gt') or 0, r.get('combat'), r.get('has_target'),
                 r.get('tfilter'), r.get('harm'), r.get('dotsecs'),
                 r.get('dead'), r.get('atk')))
