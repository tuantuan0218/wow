"""dot_autopress.decide 判据单测（纯函数，不碰 IO/内存/按键）。

增量92（2026-12-04 用户定案）口径：「插件点名哪个技能就按哪个键」
  · nxt=589  → 按 5（痛）
  · nxt=2944 → 按 6（噬灵瘟疫）
  · nxt=15286→ 按 7（吸血鬼拥抱）
  · nxt=8092 → 按 8（心灵震爆）
  · nxt=0    → 等（GCD 中，硬按会被吞；03:46 实证）
  · 未知技能 → 不按，不猜
公共门：fresh/BPState/未死/combat/has_target/frd∈{0,'?'}/账编码合法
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


# ══ 跟随 nxt：四键映射 ═══════════════════════════════════════════════

@pytest.mark.parametrize('nxt,dotsecs,expect_skill,expect_key', [
    (589,   '000000', 589,   '5'),   # 无痛 → 按 5
    (2944,  '170000', 2944,  '6'),   # 有痛、瘟疫缺 → 按 6
    (15286, '172300', 15286, '7'),   # 有痛有瘟、拥抱缺 → 按 7
    (8092,  '172321', 8092,  '8'),   # 三 DoT 都在 → 打心爆
])
def test_follow_plugin_decision(nxt, dotsecs, expect_skill, expect_key):
    skill, why = da.decide(base_state(), dotsecs=dotsecs, nxt=nxt)
    assert skill == expect_skill, why
    assert expect_key in why


def test_wait_when_gcd_active():
    """nxt=0 = GCD 中（decide 冻结导出）→ 硬按会被服务器吞（03:46 实证）。"""
    skill, why = da.decide(base_state(), dotsecs='000000', nxt=0)
    assert skill is None
    assert '等' in why


# ══ 规则C：三 DoT 全在位 + 无技能可打 → 按 9 ═════════════════════

def test_filler_when_all_dots_up_and_idle():
    """痛/瘟/拥 都在账 + nxt=0 持续超 GCD → 按 9（用户口径：剩下三个都在冷却）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=da.NINE_MIN_IDLE + 0.1)
    assert skill == da.NINE_ID, why
    assert '9' in why


def test_no_filler_when_gcd_just_started():
    """nxt=0 只在 GCD 内闪烁（< 1.6s）→ 不按 9，避免每次自己按键后重按。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.3)
    assert skill is None
    assert '等' in why


def test_no_filler_when_any_dot_missing():
    """三 DoT 必须全在位；任一段为 00 → 不按 9（让插件继续点名 DoT）。"""
    for ds in ('002321', '170021', '172300'):
        skill, why = da.decide(base_state(), dotsecs=ds, nxt=0,
                               nxt_zero_for=5.0)
        assert skill is None, ds


def test_no_filler_when_plugin_still_has_skill():
    """插件还在点名技能 → 按技能，不按 9。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=8092,
                           nxt_zero_for=5.0)
    assert skill == 8092, why


def test_unknown_skill_not_pressed():
    """插件点名表外技能 → 不按，不猜。"""
    skill, why = da.decide(base_state(), dotsecs='000000', nxt=12345)
    assert skill is None
    assert '未知技能' in why


def test_phantom_positive_tgtdots_does_not_block():
    """★假阳性地雷：tgtdots[589]=True 只是你【收到】的痛，不影响跟随 nxt。"""
    skill, why = da.decide(base_state(tgtdots={'589': True, '2944': False,
                                               '15286': False}),
                           dotsecs='000000', nxt=589)
    assert skill == 589, why


def test_enm_zero_does_not_block_when_frd_zero():
    """enm 不能当门：活跃战斗中也出现过 enm='0'（reaction 语义）。"""
    skill, why = da.decide(base_state(enm='0', atk='1', frd='0'),
                           dotsecs='000000', nxt=589)
    assert skill == 589, why


def test_secret_frd_conservative_judge():
    """frd='?'（secret 读失败）→ 保守判断，不伪造友善。"""
    skill, why = da.decide(base_state(frd='?'), dotsecs='000000', nxt=589)
    assert skill == 589, why


def test_no_press_when_friendly():
    skill, why = da.decide(base_state(frd='1', enm='0'), dotsecs='000000', nxt=589)
    assert skill is None
    assert '友善' in why


# ══ 公共门 ═══════════════════════════════════════════════════════

@pytest.mark.parametrize('kw,dotsecs,needle', [
    ({'combat': False}, '000000', '脱战'),
    ({'has_target': False}, '000000', '无目标'),
    ({'dead': True}, '000000', '死亡'),
    ({'fresh': False}, '000000', 'fresh'),
    ({'src': 'BuffProbeDB'}, '000000', '兜底'),
    ({'frd': '-'}, '000000', '目标门'),
    ({'frd': None}, '000000', '目标门'),
    ({}, '00', '账编码异常'),
    ({}, '', '账编码异常'),
    ({}, None, '账编码异常'),
])
def test_blocked_cases(kw, dotsecs, needle):
    skill, why = da.decide(base_state(**kw), dotsecs=dotsecs, nxt=589)
    assert skill is None, why
    assert needle in why


def test_stale_state_blocked():
    st = base_state(wall_ts=time.time() - 10)
    skill, why = da.decide(st, dotsecs='000000', nxt=589)
    assert skill is None
    assert '陈旧' in why


def test_key_map_matches_bindings():
    """键位与 bindings-cache.wtf 实证一致：
    bind 5 MULTIACTIONBAR6BUTTON1 / 6 ...BUTTON2 / 7 ...BUTTON3 / 8 ...BUTTON4
    bind 9 MULTIACTIONBAR6BUTTON5（规则C 填充）"""
    assert da.SKILL_KEY[589][0] == '5'
    assert da.SKILL_KEY[2944][0] == '6'
    assert da.SKILL_KEY[15286][0] == '7'
    assert da.SKILL_KEY[8092][0] == '8'
    assert da.SKILL_KEY[da.NINE_ID][0] == '9'
    for key in ('5', '6', '7', '8', '9'):
        assert key in da.VK
