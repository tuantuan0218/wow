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


# ══ 规则C v2：星辰就绪按 9；否则三 DoT 全在位 → 按 0 填充 ══════════

def test_star_pressed_when_ready_and_idle():
    """星辰就绪（PBSTARCD=0）+ nxt=0 持续超 GCD → 按 9（键 9=MAB6B5=星辰实锤）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=da.NINE_MIN_IDLE + 0.1, star_left=0, swd_left=30)
    assert skill == da.STAR_PRESS_ID, why
    assert '按 9' in why


def test_swd_priority_over_star():
    """灭（键[，18s无血量门，用户定案）就绪时优先于星辰——PRIOR_ORDER 口径。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=0)
    assert skill == da.SWD_PRESS_ID, why
    assert '按 [' in why


def test_swd_bootstrap_when_no_account():
    """swd_left=None 且星辰可读不在就绪 → 灭引导施法建账（按 [）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=30, swd_left=None)
    assert skill == da.SWD_PRESS_ID, why


def test_swd_on_cd_falls_to_star():
    """灭在 CD（剩 10s）→ 轮到星辰。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=10)
    assert skill == da.STAR_PRESS_ID, why


def test_swd_priority_over_filler():
    """灭/星辰都不可判（None）→ 灭引导仍优先于填充。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=None, swd_left=None)
    assert skill == da.SWD_PRESS_ID, why


def test_star_priority_over_filler():
    """星辰就绪时优先于填充（旧版把星辰当填充乱放=用户投诉根源）。"""
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=30)
    assert skill == da.STAR_PRESS_ID


def test_filler_key0_when_all_dots_up():
    """痛/瘟/拥 都在账 + nxt=0 持续超 GCD 且星辰在 CD → 按 0 填充。
    star None 已归第④层建账盲按，由 test_star_bootstrap_when_no_account 覆盖。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=da.NINE_MIN_IDLE + 0.1,
                           star_left=30, swd_left=30)
    assert skill == da.FILL_PRESS_ID, why
    assert '按 0' in why


def test_no_filler_when_gcd_just_started():
    """nxt=0 只在 GCD 内闪烁（< 1.6s）→ 不按，避免每次自己按键后重按。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.3, star_left=0, swd_left=30)
    assert skill is None
    assert '等' in why


def test_no_filler_when_any_dot_missing():
    """三 DoT 必须全在位；任一段为 00 → 不按 0（让插件继续点名 DoT）。"""
    for ds in ('002321', '170021', '172300'):
        skill, why = da.decide(base_state(), dotsecs=ds, nxt=0,
                               nxt_zero_for=5.0, star_left=30,
                               swd_left=10)
        assert skill is None, ds


def test_no_filler_when_plugin_still_has_skill():
    """插件还在点名技能 → 按技能，不按 9/0。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=8092,
                           nxt_zero_for=5.0, star_left=0)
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
    ★2026-12-08 键位实锤：键 9（MAB6B5）= 星辰碎片（非填充），填充改按 0。"""
    assert da.SKILL_KEY[589][0] == '5'
    assert da.SKILL_KEY[2944][0] == '6'
    assert da.SKILL_KEY[15286][0] == '7'
    assert da.SKILL_KEY[8092][0] == '8'
    assert da.SKILL_KEY[da.STAR_PRESS_ID][0] == '9'
    assert da.SKILL_KEY[da.FILL_PRESS_ID][0] == '0'
    for key in ('5', '6', '7', '8', '9', '0'):
        assert key in da.VK

def test_star_readable_wins_over_swd_bootstrap():
    """星辰可读就绪 + 灭未建账 → 星辰（可读信号优先于盲按引导，06:18 卡点回归）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=None)
    assert skill == da.STAR_PRESS_ID, why


def test_star_bootstrap_when_no_account():
    """星辰未建账（998遮罩→None）→ 建账盲按 9（死锁根治层）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=None, swd_left=10)
    assert skill == da.STAR_PRESS_ID, why
