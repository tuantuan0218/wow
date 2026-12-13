# -*- coding: utf-8 -*-
"""combat_acceptance 核心函数测试：合成日志/合成 jsonl，无 subprocess、无真实时间依赖。

C1 口径（判据修正版）：不变量=决策目标与实际按键不一致——
决策行以 `→ 按 8` 结尾（含「震爆成品 CD=0 … → 按 8（优先于星辰/鞭子）」
「插件点名 心灵震爆(8092) → 按 8」两形态）后 3s 内却按了 9/0/[ 才算插队。
旧「决策行含 心爆0s」是四舍五入显示（0.4s 也打 0s），不可做锚（dot_autopress.log:57615）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                '..', 'tools'))
import combat_acceptance as ca  # noqa: E402

DAY0 = 1000.0  # 注入的当日 0 点 epoch


def L(h, mi, s, msg):
    return f'{h:02d}:{mi:02d}:{s:02d} {msg}\n'


def wall(h, mi, s, day0=DAY0):
    return day0 + h * 3600 + mi * 60 + s


def press(h, mi, s, key='9', name='星辰碎片', n=1):
    return L(h, mi, s, f'[PRESS] #{n} 按 {key}（{name}）')


def decision8(h, mi, s, form=0):
    if form == 0:  # 震爆成品 CD=0 形态
        return L(h, mi, s, f'✓ 震爆成品 CD=0 + 插件无技能可打 202.3s → 按 8（优先于星辰/鞭子）')
    return L(h, mi, s, f'✓ 插件点名 心灵震爆(8092) → 按 8')  # 插件点名形态


def buqie(h, mi, s, name='吸血鬼拥抱(15286)'):
    return L(h, mi, s, f'· [不切] 本地 ready=拥缺 但插件点名 {name}（观察）')


# ── C1 ──
def test_c1_hit_form_cd0():
    """「震爆成品 CD=0 → 按 8」后 2s 内按 9 → FAIL（真实 04:45:26 形态）。"""
    lines = [
        decision8(10, 0, 0, form=0),
        press(10, 0, 2, key='9', name='星辰碎片', n=7),
    ]
    code, r = ca.run(lines, [], day0=DAY0)
    assert r['c1_fail'] and len(r['c1_hits']) == 1
    assert r['c1_hits'][0][:3] == (10 * 3600 + 2, '9', '星辰碎片')
    assert code == 1


def test_c1_hit_form_plugin_named():
    """「插件点名 心灵震爆(8092) → 按 8」后按 0 → FAIL（真实 04:15:31 形态）。"""
    lines = [
        decision8(10, 0, 0, form=1),
        press(10, 0, 1, key='0', name='精神鞭笞', n=3),
    ]
    code, r = ca.run(lines, [], day0=DAY0)
    assert r['c1_fail'] and code == 1


def test_c1_real_log_line_57615_pass():
    """真实日志 57615 行形态：✓ 心爆0s/灭14s + …星辰就绪…→ 按 9，后随按 9。

    决策行目标就是按 9，与实际按键一致 → 不算插队（心爆0s 是四舍五入
    显示，不可做锚；本用例锁死不误报）。
    """
    lines = [
        L(10, 0, 49, '✓ 心爆0s/灭14s + 瘟疫/拥抱在账 + 星辰就绪（剩 0s，'
                     '传感器降级 mb=False/swd=False/star=False）→ 按 9'),
        L(10, 0, 49, '· 本地GCD闸（成功回执后 1.75s / 拒绝重按底 1.3s）→ 等'),
        press(10, 0, 49, key='9', name='星辰碎片', n=25),
    ]
    code, r = ca.run(lines, [], day0=DAY0)
    assert not r['c1_fail'] and r['c1_hits'] == []


def test_c1_no_hit_out_of_window():
    """决策 → 按 8 在 3s 窗口之外（5s 后才按 9）→ 不算。"""
    lines = [
        decision8(10, 0, 0, form=1),
        press(10, 0, 5),
    ]
    _, r = ca.run(lines, [], day0=DAY0)
    assert not r['c1_fail']


def test_c1_bracket_key_counts():
    """决策 → 按 8 后按 [（灭）也计插队。"""
    lines = [
        decision8(10, 0, 0, form=0),
        press(10, 0, 1, key='[', name='暗言术：灭', n=2),
    ]
    code, r = ca.run(lines, [], day0=DAY0)
    assert r['c1_fail'] and code == 1


# ── C2 ──
def test_c2_long_cluster_fail():
    """6 条 [不切] 相邻 ≤30s，跨度 90s>60s → FAIL。"""
    lines = [press(10, 0, 0, key='8', name='心爆', n=1)]
    lines += [buqie(10, 0, i * 18) for i in range(6)]
    code, r = ca.run(lines, [], day0=DAY0)
    assert r['c2_fail'] and r['c2_info'][0] == 6
    assert r['c2_info'][1] == 90
    assert code == 1

    lines = [press(10, 0, 0, key='8', name='心爆', n=1),
             buqie(10, 0, 0), buqie(10, 0, 10)]
    walls = [DAY0 + 10 * 3600, DAY0 + 10 * 3600 + 1.5]
    code, r = ca.run(lines, walls, day0=DAY0)
    assert not r['c2_fail'] and not r['c3_insufficient'] and code == 0


def test_c2_gap_31s_splits_cluster():
    """31s 间隔切成两簇，各自都不达标 → PASS。"""
    lines = [press(10, 0, 0, key='8', name='心爆', n=1),
             buqie(10, 0, 0), buqie(10, 0, 20),
             buqie(10, 1, 0), buqie(10, 1, 20)]
    _, r = ca.run(lines, [], day0=DAY0)
    assert not r['c2_fail']


# ── C3 ──
def test_c3_hit():
    """窗口内两个 wall 相差 0.4s → <800ms 连击 FAIL。"""
    ts = 10 * 3600
    lines = [L(10, 0, 0, '[PRESS] #1 按 8（心爆）'),
             L(10, 0, 5, '10:00:05 done')]
    walls = [DAY0 + ts, DAY0 + ts + 0.4]
    code, r = ca.run(lines, walls, day0=DAY0)
    assert r['c3_fail'] and len(r['spam_gaps']) == 1
    assert abs(r['spam_gaps'][0] - 0.4) < 1e-9
    assert code == 1


def test_c3_clean():
    """全部间隔 ≥1s → PASS，exit 0。"""
    ts = 10 * 3600
    lines = [L(10, 0, 0, '[PRESS] #1 按 8（心爆）'),
             L(10, 0, 4, '[OK] 心灵震爆 已上账 6s')]
    walls = [DAY0 + ts, DAY0 + ts + 1.0, DAY0 + ts + 2.5]
    code, r = ca.run(lines, walls, day0=DAY0)
    assert not r['c3_fail'] and not r['c3_insufficient'] and code == 0


def test_c3_no_walls_is_insufficient_exit2():
    """log 有按压但 jsonl 窗口内 0 条墙钟 → C3 数据不足，整体退出码 2。"""
    lines = [L(10, 0, 0, '[PRESS] #1 按 8（心爆）')]
    code, r = ca.run(lines, [], day0=DAY0)
    assert r['c3_insufficient'] and code == 2
    assert '数据不足' in ca.report(r)


# ── 退出码 / 数据不足 ──
def test_exit2_no_press():
    """窗口内无 [PRESS] → 退出码 2 + 数据不足。"""
    lines = [decision8(10, 0, 0, form=1), buqie(10, 0, 1)]
    code, r = ca.run(lines, [], day0=DAY0)
    assert code == 2 and r['data_insufficient'] and r['n_press'] == 0
    assert '数据不足' in ca.report(r)


def test_exit0_all_pass():
    """有按压、jsonl 有墙钟、无任何 FAIL → 退出码 0。"""
    lines = [
        L(10, 0, 0, '✓ 心爆6s/灭15s + 插件无技能可打 2.0s → 按 0 填充'),
        press(10, 0, 1, key='0', name='精神鞭笞', n=1),
        L(10, 0, 3, '[OK] 心灵震爆 已上账 6s'),
    ]
    walls = [DAY0 + 10 * 3600 + 1, DAY0 + 10 * 3600 + 2.2]
    code, r = ca.run(lines, walls, day0=DAY0)
    assert code == 0 and not r['data_insufficient']
    assert 'PASS' in ca.report(r)


# ── --since 过滤 ──
def test_since_filter(tmp_path):
    p = tmp_path / 'log.txt'
    p.write_text(
        L(9, 0, 0, '[PRESS] #1 按 8（心爆）') +
        L(10, 0, 0, '[PRESS] #2 按 8（心爆）'),
        encoding='utf-8')
    lines = ca.read_window_lines(str(p), since=ca.parse_hhmm('09:30'))
    assert len(lines) == 1 and lines[0].startswith('10:00:00')
    lines2 = ca.read_window_lines(str(p), since=None, tail=1)
    assert len(lines2) == 1 and lines2[0].startswith('10:00:00')


def test_since_with_seconds(tmp_path):
    p = tmp_path / 'log.txt'
    p.write_text(
        L(10, 0, 0, '[PRESS] #1 按 8（心爆）') +
        L(10, 0, 10, '[PRESS] #2 按 8（心爆）'),
        encoding='utf-8')
    lines = ca.read_window_lines(str(p), since=ca.parse_hhmm('10:00:05'))
    assert len(lines) == 1 and lines[0].startswith('10:00:10')
