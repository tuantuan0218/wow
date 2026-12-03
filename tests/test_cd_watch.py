"""cd_watch.snapshot 单测：四技能 CD 语义与诚实标注。

重点覆盖 2026-12-04 的真实教训：
  · 脱战/无目标时 nxt=0 是「未决策」不是「GCD 中」——
    拿它判 GCD 会造成「脱战却显示 GCD 中」的假阳性（首拍实测过）。
  · 痛的账有值 ≠ 痛在身（驱散/抵抗时账虚挂最长 24s，
    实测账初值=24s：强化痛天赋 18+6）→ 必须标 verified=False。
  · 痛账为空 = 确定缺失 → verified=True。
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cd_watch  # noqa: E402


def _state(**kw):
    st = {
        'wall_ts': time.time(),
        'src': 'BPState',
        'fresh': True,
        'dead': False,
        'combat': False,
        'has_target': False,
        'frd': '-',
        'mana': 3520.0,
    }
    st.update(kw)
    return st


@pytest.fixture
def patch(monkeypatch):
    """把 state 与账通道都替换成可控值。"""
    def _apply(st=None, dotsecs='000000', nxt=0.0, harm=0.0):
        st = st if st is not None else _state()
        monkeypatch.setattr(cd_watch, 'read_state', lambda: st)
        monkeypatch.setattr(cd_watch, 'read_ledger',
                            lambda box: (dotsecs, nxt, harm))
    return _apply


# ══ 心爆 GCD 判定的假阳性（本次修复的 bug）═══════════════════════════

def test_mindblast_not_gcd_when_out_of_combat(patch):
    """脱战 + 无目标 + nxt=0 → 不能报「GCD 中」（GCD 不可能在转）。"""
    patch(_state(combat=False, has_target=False), '000000', 0.0)
    s = cd_watch.snapshot([None, 0])
    mb = s['skills']['心爆']
    assert mb['ready'] is True
    assert 'GCD 未知' in mb['note']


def test_mindblast_gcd_when_in_combat_and_nxt_zero(patch):
    """战斗中 + 有目标 + nxt=0 → 插件冻结导出 = GCD 中。"""
    patch(_state(combat=True, has_target=True, frd='0'), '000000', 0.0)
    s = cd_watch.snapshot([None, 0])
    mb = s['skills']['心爆']
    assert mb['ready'] is False
    assert mb['note'] == 'GCD 中'


def test_mindblast_ready_when_nxt_names_skill(patch):
    """nxt 点名了别的技能 → GCD 已过，心爆可放。"""
    patch(_state(combat=True, has_target=True, frd='0'), '000000', 589.0)
    s = cd_watch.snapshot([None, 0])
    assert s['skills']['心爆']['ready'] is True


# ══ 瘟疫 / 拥抱：cd == 持续时间，账即真值 ═══════════════════════════

def test_plague_and_embrace_cd_from_ledger(patch):
    patch(_state(combat=True, has_target=True, frd='0'), '172321', 8092.0)
    s = cd_watch.snapshot([None, 0])
    assert s['skills']['瘟疫']['cd_left'] == 23
    assert s['skills']['瘟疫']['ready'] is False
    assert s['skills']['拥抱']['cd_left'] == 21
    assert s['skills']['拥抱']['ready'] is False


def test_plague_ready_when_segment_zero(patch):
    patch(_state(combat=True, has_target=True, frd='0'), '170000', 2944.0)
    s = cd_watch.snapshot([None, 0])
    assert s['skills']['瘟疫']['ready'] is True
    assert s['skills']['拥抱']['ready'] is True


# ══ 痛：账 ≠ 真值，必须诚实标注 ═══════════════════════════════════

def test_pain_present_is_unverified(patch):
    """★账里有痛 ≠ 痛真在身（驱散/抵抗时账虚挂最长 24s，实测初值）
    → 不得标 verified。"""
    patch(_state(combat=True, has_target=True, frd='0'), '172300', 8092.0)
    s = cd_watch.snapshot([None, 0])
    pain = s['skills']['痛']
    assert pain['cd_left'] == 17
    assert pain['verified'] is False
    assert '无法确认' in pain['note']


def test_pain_missing_is_verified(patch):
    """账为空 → 确定缺失（可以放心补）。"""
    patch(_state(combat=True, has_target=True, frd='0'), '000000', 589.0)
    s = cd_watch.snapshot([None, 0])
    pain = s['skills']['痛']
    assert pain['ready'] is True
    assert pain['verified'] is True


# ══ 通道异常 ═══════════════════════════════════════════════════

@pytest.mark.parametrize('bad', ['', '00', 'v12|20583.8', None, 'abcdef'])
def test_bad_ledger_reported(patch, bad):
    patch(_state(combat=True, has_target=True), bad, 0.0)
    s = cd_watch.snapshot([None, 0])
    assert 'err' in s
    assert 'skills' not in s or not s['skills']
