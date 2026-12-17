"""harm vs tfilter 交叉表：区分 GetUnitAuras 抛错(None) / 返回0 / 返回>=1。"""
import json
from collections import Counter, defaultdict

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
has_harm = [r for r in rows if 'harm' in r]
ooc_ht = [r for r in has_harm
          if r.get('combat') is False and r.get('has_target')]

tab = defaultdict(Counter)
for r in ooc_ht:
    h = r.get('harm')
    hk = 'None(抛错?)' if h is None else ('0' if h == 0 else '>=1')
    tab[r.get('tfilter')][hk] += 1
print('OOC+有目标：tfilter × harm 交叉表')
for tf in sorted(tab, key=lambda x: str(x)):
    print('  tfilter=%s → %s' % (tf, dict(tab[tf])))

# 战斗中的 harm
cb = [r for r in has_harm if r.get('combat') and r.get('has_target')]
tab2 = defaultdict(Counter)
for r in cb:
    h = r.get('harm')
    hk = 'None' if h is None else ('0' if h == 0 else '>=1')
    tab2[r.get('tfilter')][hk] += 1
print('\n战斗中+有目标：tfilter × harm')
for tf in sorted(tab2, key=lambda x: str(x)):
    print('  tfilter=%s → %s' % (tf, dict(tab2[tf])))

# harm>=1 时 tseen 有什么
h1 = [r for r in has_harm if (r.get('harm') or 0) >= 1]
print('\nharm>=1 帧数:', len(h1), ' tfilter分布:',
      Counter(r.get('tfilter') for r in h1))
names = Counter()
for r in h1:
    for n in (r.get('tseen') or []):
        names[n] += 1
print('  这些帧的 tseen 名字:', dict(names))
print('  这些帧 combat:', Counter(r.get('combat') for r in h1))

# harm=0 帧呢
h0 = [r for r in has_harm if r.get('harm') == 0]
n0 = Counter()
for r in h0:
    for n in (r.get('tseen') or []):
        n0[n] += 1
print('\nharm==0 帧数:', len(h0), ' tfilter分布:',
      Counter(r.get('tfilter') for r in h0))
print('  tseen 名字:', dict(n0) if n0 else '(全空)')
