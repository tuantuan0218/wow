# -*- coding: utf-8 -*-
"""早退分支离线仿真：不改任何产线文件，只在内存里跑 pending 判定逻辑。
证明：UIERR 增量时当拍结案（不等满窗口），且无增量时落回原超时分派。
"""
import sys, time, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import importlib.util
spec = importlib.util.spec_from_file_location('da', os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'dot_autopress.py'))
da = importlib.util.module_from_spec(spec); spec.loader.exec_module(da)

print('=== 早退判定仿真（与产线同一段代码路径）===')
snap = {'uierr_n': 100, 'mbfail_n': 50}

cases = [
    # (描述, rcpt, 当前uierr_n, uierr_msg, 当前mbfail_n, mbfail_sid, 期望)
    ('MB 冷却中拒绝，200ms 内', ('m', 5, snap), 101, '法术还没有准备好。', 50, 10946, '早退+冷却'),
    ('MB 被打断，200ms 内',     ('m', 5, snap), 101, '被打断',            50, 10946, '早退+瞬态'),
    ('MB 法力不足',            ('m', 5, snap), 101, '法力值不足',        50, 10946, '早退+环境'),
    ('DoT 痛冷却中拒绝',        ('d', None, snap), 101, '法术还没有准备好。', 50, 10946, '早退+冷却'),
    ('DoT 目标无效',           ('d', None, snap), 101, '无效的目标',       50, 10946, '早退+环境'),
    ('计数没变(GCD吞键)',       ('m', 5, snap), 100, '被打断',            50, 10946, '落回超时'),
    ('只有MBFAIL增量',         ('m', 5, snap), 100, None,               51, 10946, '早退+失败事件'),
    ('无快照(旧版rcpt)',        ('m', 5),       101, '被打断',            50, 10946, '落回超时'),
]
ok = 0
for desc, rcpt, un, um, mn, ms, expect in cases:
    why = da.reject_reason('x', rcpt, un, um, mn, ms)
    if why:
        if da.is_cd_rejection(why):
            got = '早退+冷却'
        elif da.is_transient_rejection(why):
            got = '早退+瞬态'
        elif '施法失败' in why:
            got = '早退+失败事件'
        else:
            got = '早退+环境'
    else:
        got = '落回超时'
    mark = '✓' if got == expect else '✗'
    if got == expect: ok += 1
    print(f'  {mark} {desc:26s} → {got:12s}  ({why})')
print(f'\n{ok}/{len(cases)} 通过')

print('\n=== 安全门保留核验（decide 纯函数，逐项）===')
import json
def base(**kw):
    st = {'wall_ts': time.time(), 'src': 'BPState', 'fresh': True,
          'dead': False, 'combat': True, 'has_target': True, 'frd': '0'}
    st.update(kw); return st
checks = [
    ('probe fresh=False', base(fresh=False), True),
    ('非 BPState 兜底源', base(src='BuffProbeDB'), True),
    ('脱战', base(combat=False), True),
    ('无目标', base(has_target=False), True),
    ('玩家死亡', base(dead=True), True),
    ('友善目标 frd=1', base(frd='1'), True),
    ('frd 不可用', base(frd=None), True),
    ('state 陈旧', base(wall_ts=time.time()-99), True),
    ('nxt=589 已知 → 必须能按(应答性回归)', base(), False),
]
allok = True
for desc, st, expect_none in checks:
    skill, why = da.decide(st, dotsecs='000000', nxt=589)
    good = ((skill is None) == expect_none)
    print(f'  {"✓" if good else "✗"} {desc:20s} → skill={skill}  ({why})')
    allok = allok and good
# 未知 nxt
skill, why = da.decide(base(), dotsecs='000000', nxt=99999)
print(f'  {"✓" if skill is None else "✗"} 未知 nxt=99999        → skill={skill}')
allok = allok and (skill is None)
print(f'\n安全门 {"全部保留" if allok else "有破口!"}')
sys.exit(0 if (ok == len(cases) and allok) else 1)
