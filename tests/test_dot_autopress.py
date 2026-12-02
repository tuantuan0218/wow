"""dot_autopress.decide 判据单测（纯函数，不碰 IO/内存/按键）。

覆盖 current.md 里「假阳性地雷」那条教训：
  · 账里没痛 + 非友善 + 战斗中 → 按
  · tgtdots[589]=True 但账里没痛 → 仍然【要按】（tgtdots 假阳性不得拦截）
  · frd='1' 友善 → 不按
  · enm='0' 但 frd='0' → 要按（enm 不作门）
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import dot_autopress as da  # noqa: E402


def base_state(**kw):
    st = {
        'wall_ts': time.time(),
        'src': 'BPState',
        'fresh': True,
        'dead': False,
        'combat': True,
        'has_target': True,
        'frd': '0',
        'atk': '1',
        'enm': '1',
        'tfilter': '1',
        'tseen': ['[ERR:GetAuraDataByIndex(): Auras cannot be ac]'],
        'tgtdots': {'589': False, '2944': False, '15286': False},
    }
    st.update(kw)
    return st


def test_press_when_combat_hostile_no_pain():
    ok, why = da.decide(base_state(), dotsecs='000000', nxt=0)
    assert ok, why


def test_no_press_when_pain_on_ledger():
    ok, why = da.decide(base_state(), dotsecs='170000', nxt=0)
    assert not ok
    assert '账里有痛' in why


def test_no_press_when_friendly():
    ok, why = da.decide(base_state(frd='1', enm='0'), dotsecs='000000', nxt=0)
    assert not ok
    assert '友善' in why


def test_enm_zero_does_not_block_when_frd_zero():
    """enm 不能当门：活跃战斗中也出现过 enm='0'（reaction 语义）。"""
    ok, why = da.decide(base_state(enm='0', atk='1', frd='0'),
                        dotsecs='000000', nxt=0)
    assert ok, why


def test_secret_frd_conservative_judge():
    """frd='?'（secret 读失败）→ 保守判断，不伪造友善。"""
    ok, why = da.decide(base_state(frd='?'), dotsecs='000000', nxt=0)
    assert ok, why


def test_phantom_positive_tgtdots_must_not_block():
    """★假阳性地雷：tgtdots[589]=True 可能只是你【收到】的痛。
    账里没痛 → 仍然必须补。"""
    ok, why = da.decide(base_state(tgtdots={'589': True, '2944': False,
                                            '15286': False}),
                        dotsecs='000000', nxt=0)
    assert ok, why


@pytest.mark.parametrize('kw,dotsecs,nxt,needle', [
    ({'combat': False}, '000000', 0, '脱战'),
    ({'has_target': False}, '000000', 0, '无目标'),
    ({'dead': True}, '000000', 0, '死亡'),
    ({'fresh': False}, '000000', 0, 'fresh'),
    ({'src': 'BuffProbeDB'}, '000000', 0, '兜底'),
    ({'frd': '-'}, '000000', 0, '目标门'),
    ({'frd': None}, '000000', 0, '目标门'),
    ({}, '00', 0, '账编码异常'),
    ({}, '', 0, '账编码异常'),
    ({}, None, 0, '账编码异常'),
    ({}, '000000', 8092, '插件要求'),
])
def test_blocked_cases(kw, dotsecs, nxt, needle):
    ok, why = da.decide(base_state(**kw), dotsecs=dotsecs, nxt=nxt)
    assert not ok, why
    assert needle in why


def test_stale_state_blocked():
    st = base_state(wall_ts=time.time() - 10)
    ok, why = da.decide(st, dotsecs='000000', nxt=0)
    assert not ok
    assert '陈旧' in why


def test_default_key_is_5():
    """用户口径：按 5（bindings: bind 5 MULTIACTIONBAR6BUTTON1）。"""
    src = (ROOT / 'tools' / 'dot_autopress.py').read_text(encoding='utf-8')
    assert "ap.add_argument('--key', default='5'" in src
    assert '"5": 0x35' in src
