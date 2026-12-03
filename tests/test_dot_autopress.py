"""dot_autopress.decide 判据单测（纯函数，不碰 IO/内存/按键）。

增量90（2026-12-04）判据：
  · 账里没痛 + 非友善 + 战斗中 → 按 5
  · ★nxt=589（插件自己要痛）→ 必须放行按 5（12-04 修复：旧判据挂起 = 「战斗中不能判断痛」根因）
  · 账有痛 + 瘟疫缺 + nxt=2944/0 → 按 6（噬灵瘟疫，用户口径）
  · 瘟疫已在账 → 不按 6
  · nxt=8092（插件要心爆）→ 双规则都挂起
  · tgtdots[589]=True 但账里没痛 → 仍然【要按】（tgtdots 假阳性不得拦截）
  · frd='1' 友善 → 不按；enm='0' 但 frd='0' → 要按（enm 不作门）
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


# ══ 规则A：补痛（只在插件要痛 nxt=589 时；nxt=0=GCD 中等待）═════════════════

def test_press_when_plugin_wants_pain():
    """★核心：nxt=589 = GCD 已结束且插件判定缺痛 → 按，必落地。"""
    action, why = da.decide(base_state(), dotsecs='000000', nxt=589)
    assert action == '5', why


def test_wait_when_gcd_active():
    """nxt=0 = GCD 中/决策待定，此刻按键会被吞（03:46:36-40 实测）→ 等。"""
    action, why = da.decide(base_state(), dotsecs='000000', nxt=0)
    assert action is None
    assert '等' in why


def test_wait_when_plugin_wants_mindblast():
    action, why = da.decide(base_state(), dotsecs='000000', nxt=8092)
    assert action is None
    assert '等' in why


def test_no_press_when_pain_on_ledger_and_plague_up():
    action, why = da.decide(base_state(), dotsecs='172300', nxt=0)
    assert action is None
    assert '都在位' in why


def test_no_press_when_friendly():
    action, why = da.decide(base_state(frd='1', enm='0'), dotsecs='000000', nxt=0)
    assert action is None
    assert '友善' in why


def test_enm_zero_does_not_block_when_frd_zero():
    """enm 不能当门：活跃战斗中也出现过 enm='0'（reaction 语义）。"""
    action, why = da.decide(base_state(enm='0', atk='1', frd='0'),
                            dotsecs='000000', nxt=589)
    assert action == '5', why


def test_secret_frd_conservative_judge():
    """frd='?'（secret 读失败）→ 保守判断，不伪造友善。"""
    action, why = da.decide(base_state(frd='?'), dotsecs='000000', nxt=589)
    assert action == '5', why


def test_phantom_positive_tgtdots_must_not_block():
    """★假阳性地雷：tgtdots[589]=True 可能只是你【收到】的痛。
    账里没痛 → 仍然必须补。"""
    action, why = da.decide(base_state(tgtdots={'589': True, '2944': False,
                                                '15286': False}),
                            dotsecs='000000', nxt=589)
    assert action == '5', why


# ══ 规则B：噬灵瘟疫（账有痛 + 瘟疫缺 + 插件要瘟疫 → 按 6）═════════════

def test_plague_press_when_pain_up_and_plague_missing():
    action, why = da.decide(base_state(), dotsecs='170000', nxt=2944)
    assert action == '6', why


def test_plague_wait_when_gcd_active():
    action, why = da.decide(base_state(), dotsecs='170000', nxt=0)
    assert action is None
    assert '等' in why


def test_plague_no_press_when_plague_already_up():
    action, why = da.decide(base_state(), dotsecs='172300', nxt=0)
    assert action is None
    assert '都在位' in why


def test_plague_blocked_when_plugin_wants_mindblast():
    action, why = da.decide(base_state(), dotsecs='170000', nxt=8092)
    assert action is None
    assert '等' in why


def test_pain_takes_priority_over_plague():
    """痛缺 + 瘟疫也缺 + 插件要痛 → 先补痛（按 5，不按 6）。"""
    action, why = da.decide(base_state(), dotsecs='000000', nxt=589)
    assert action == '5', why


# ══ 公共门 ═══════════════════════════════════════════════════════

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
])
def test_blocked_cases(kw, dotsecs, nxt, needle):
    action, why = da.decide(base_state(**kw), dotsecs=dotsecs, nxt=nxt)
    assert action is None, why
    assert needle in why


def test_stale_state_blocked():
    st = base_state(wall_ts=time.time() - 10)
    action, why = da.decide(st, dotsecs='000000', nxt=0)
    assert action is None
    assert '陈旧' in why


def test_default_keys_are_5_and_6():
    """用户口径：按5=痛 / 按6=噬灵瘟疫（bindings-cache.wtf 实证
    bind 5 MULTIACTIONBAR6BUTTON1 / bind 6 MULTIACTIONBAR6BUTTON2）。"""
    src = (ROOT / 'tools' / 'dot_autopress.py').read_text(encoding='utf-8')
    assert "ap.add_argument('--key', default='5'" in src
    assert "ap.add_argument('--key6', default='6'" in src
    assert '"5": 0x35' in src and '"6": 0x36' in src
