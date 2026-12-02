"""端到端验证 v12 门判据四态（parse → should_judge_target）。"""
import sys

sys.path.insert(0, r'D:\tdsh\wow\tools')
import buffprobe_live as bl
import dot_check as dc

BASE = ('v12|100.0|0|0|0|0|100|200|300|400|0|0|;||589=0;2944=0;15286=0;'
        '|1|{tf}|{atk}|{enm}|{frd}')
cases = [
    ('友善(队友/绿名)', '1', '1', '0', '1'),
    ('中立黄名', '1', '1', '0', '0'),
    ('敌对红名', '1', '1', '1', '0'),
    ('脱战后原怪', '1', '0', '1', '0'),
    ('secret失败', '1', '0', '1', '?'),
]
print('%-14s %-4s %-4s %-4s %-4s %s' % ('场景', 'tf', 'atk', 'enm', 'frd', '判定'))
for tag, tf, atk, enm, frd in cases:
    s = BASE.format(tf=tf, atk=atk, enm=enm, frd=frd)
    d = bl.parse_bpstate(s)
    j, why = dc.should_judge_target(d)
    print('%-14s %-4s %-4s %-4s %-4s 判断=%s (%s)'
          % (tag, d['tfilter'], d['atk'], d['enm'], d['frd'], j, why))

# 无目标
d = bl.parse_bpstate(BASE.format(tf='1', atk='-', enm='-', frd='-'))
print('无目标         判断=%s' % (dc.should_judge_target(d),))

# v11 legacy
v11 = 'v11|100.0|0|0|0|0|100|200|300|400|0|0|;||589=0;2944=0;15286=0;|1|1|1|1'
d = bl.parse_bpstate(v11)
print('v11 legacy enm=1 判断=%s' % (dc.should_judge_target(d),))
v11b = 'v11|100.0|0|0|0|0|100|200|300|400|0|0|;||589=0;2944=0;15286=0;|1|1|1|0'
print('v11 legacy enm=0 判断=%s' % (dc.should_judge_target(bl.parse_bpstate(v11b)),))
