# -*- coding: utf-8 -*-
"""auto_rotator 单测：事件驱动翻页（CD 转好瞬间）+ two-stage 顺序铁律。

2026-12-06：decide() 已被 pick_event()/step() 取代（事件语义根治来回翻页），
旧 decice 六项已改写为新语义，并补上「顺序 / 假翻页」两个真实踩坑回归。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import auto_rotator as A  # noqa: E402


def E(left, dur=30.0):
    return {'left': left, 'dur': dur}


# ── pick_event：转好事件语义 ────────────────────────────────────────
def test_event_fires_on_crossing():
    """left 从 >0.4 跨到 ≤0.4 = 事件。"""
    assert A.pick_event({'瘟疫': E(0)}, {'瘟疫': 24.0}) == '瘟疫'


def test_continuous_ready_is_not_event():
    """★「持续可放」不是事件（06:5x 定案：翻页刷屏的根因）。"""
    assert A.pick_event({'瘟疫': E(0)}, {'瘟疫': 0.0}) is None
    assert A.pick_event({'瘟疫': E(-5)}, {'瘟疫': -3}) is None


def test_first_sight_not_event():
    """首次见到（prev 缺失）不判事件，防冷启动假翻。"""
    assert A.pick_event({'瘟疫': E(0)}, {}) is None


def test_priority_plague_first():
    """★2026-12-07 语义对齐（退役遗留）：同拍 ≥2 个跨零 = 脱战批量归零特征 →
    整拍弃判。旧用例期待「同批按瘟疫优先翻页」，那是 12-06 的语义，已被
    12-07 弃判规则取代（代码先行、测试未跟上 → 曾报红）。
    单事件场景的优先级由主循环选择器 PRIOR_ORDER 负责，见 test_select_*。
    """
    assert A.pick_event({'瘟疫': E(0), '拥抱': E(0), '灭': E(0)},
                        {'瘟疫': 9, '拥抱': 9, '灭': 9}) is None


def test_priority_embrace_when_plague_not_event():
    """只有拥抱一个跨零 → 就是事件（单事件不受弃判影响）。"""
    assert A.pick_event({'瘟疫': E(10), '拥抱': E(0)},
                        {'瘟疫': 10, '拥抱': 30}) == '拥抱'


def test_multi_event_discarded():
    """★弃判规则本身的回归：任一同拍多事件组合 → None（不再比优先级/left）。"""
    assert A.pick_event({'灭': E(0.1), '震爆': E(0.2)},
                        {'灭': 5, '震爆': 5}) is None
    assert A.pick_event({'灭': E(0.2), '星辰碎片': E(0.1)},
                        {'灭': 5, '星辰碎片': 5}) is None
    # 只有一个跨零时照常出事件（哪怕另一个也早就绪）
    assert A.pick_event({'灭': E(0.1), '震爆': E(0.0)},
                        {'灭': 5, '震爆': 0.0}) == '灭'


def test_missing_entries_tolerated():
    assert A.pick_event({}, {}) is None
    assert A.pick_event({'灭': {'left': None}}, {'灭': 5}) is None
    assert A.pick_event({'灭': E(0)}, {'灭': 5}) == '灭'


def test_unknown_spell_ignored():
    """不在 SPELLS 里的键不参与。"""
    assert A.pick_event({'痛': E(0)}, {'痛': 5}) is None


# ── step：顺序铁律 + 假翻页回归 ────────────────────────────────────
def test_step_event_sequence():
    """真实拍序：prev 记上一拍，转好那拍触发一次且仅一次。"""
    prev = {}
    a = False
    out = []
    for left in (24.0, 23.5, 0.2, 0.0, 0.0):
        nm, a = A.step({'瘟疫': E(left)}, prev, True, a)
        out.append(nm)
    assert out == [None, None, '瘟疫', None, None]


def test_step_idle_residual_no_fake_flip():
    """★回归（advisor 指出）：脱战期 prev 残留 5，进战斗首拍 left=0
    不得假翻页——inactive→active 第一拍只 seed。"""
    prev = {'灭': 5.0}
    nm, act = A.step({'灭': E(0.0)}, prev, True, False)
    assert nm is None and act is True
    assert prev['灭'] == 0.0
    # 下一拍是「持续可放」→ 仍不翻
    nm, act = A.step({'灭': E(0.0)}, prev, True, True)
    assert nm is None


def test_step_inactive_keeps_stale_prev():
    """inactive 拍不更新 prev（帧可能缺席；陈旧由下一拍 seed 兜住）。"""
    prev = {'瘟疫': 24.0}
    nm, act = A.step({'瘟疫': E(0.0)}, prev, False, True)
    assert nm is None and act is False and prev['瘟疫'] == 24.0


def test_step_decides_before_seeding():
    """★顺序铁律回归：先 seed 再判 = was==now，事件永不成立。"""
    prev = {'灭': 5.0}
    nm, act = A.step({'灭': E(0.0)}, prev, True, True)   # 已活跃拍
    assert nm == '灭', '判事件必须用旧 prev（5.0），否则真机永不翻页'


def test_step_consumed_event_not_repeated():
    """翻页后调用方把 prev 压到 ≤0 → 下一拍不再触发。"""
    prev = {'瘟疫': 24.0}
    nm, act = A.step({'瘟疫': E(0.1)}, prev, True, True)
    assert nm == '瘟疫'
    prev[nm] = 0.0
    nm2, _ = A.step({'瘟疫': E(0.0)}, prev, True, act)
    assert nm2 is None
