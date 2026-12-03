"""dot_scheduler.decide 判据单测（纯函数，不碰 IO/内存/按键）。

增量97（2026-12-04 用户定案）：
  「身上没有痛你就排着打，打 CD 最长的技能就完事了」

  · 队列按 CD 由长到短：拥抱30 → 瘟疫24 → 痛0 → 心爆填充
    ★与 PBRotate 内建顺序（痛→瘟疫→拥抱）相反，用户口径是 CD 长先。
  · 痛无法判定真值（四条路实测封死）→ 退回账：账空则补、账>0 跳过。
  · frd 收紧为只认 '0'（'?' 友善性未知时不自动打伤害 DoT）。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import dot_scheduler as ds  # noqa: E402


def base_state(**kw):
    st = {
        'wall_ts': time.time(),
        'src': 'BPState',
        'fresh': True,
        'dead': False,
        'combat': True,
        'has_target': True,
        'frd': '0',
    }
    st.update(kw)
    return st


# ══ 队列顺序：CD 长的先打 ═══════════════════════════════════════════

def test_embrace_first_when_all_ready():
    """全空账 + GCD 已过 → 先打拥抱（CD 30s 最长）。"""
    tid, why = ds.decide(base_state(), dotsecs='000000', nxt=589.0)
    assert tid == 15286, why
    assert '拥抱' in why


def test_plague_second_after_embrace_up():
    """拥抱已在账（seg2=29）→ 下一个打瘟疫（CD 24s）。"""
    tid, why = ds.decide(base_state(), dotsecs='000029', nxt=589.0)
    assert tid == 2944, why
    assert '瘟疫' in why


def test_pain_third_when_dots_up():
    """拥抱、瘟疫都在（seg1=24 seg2=29）→ 打痛（账空）。"""
    tid, why = ds.decide(base_state(), dotsecs='002429', nxt=589.0)
    assert tid == 589, why
    assert '痛' in why


def test_mindblast_when_all_dots_up():
    """三 DoT 都在账 → 打心爆填充。"""
    tid, why = ds.decide(base_state(), dotsecs='172429', nxt=8092.0)
    assert tid == 8092, why
    assert '震爆' in why


def test_queue_order_matches_cd_desc():
    """QUEUE 必须按 CD 降序（用户口径：打 CD 最长的）。"""
    cds = [q[4] for q in ds.QUEUE]
    assert cds == sorted(cds, reverse=True), ds.QUEUE
    assert ds.QUEUE[0][0] == 15286      # 拥抱 30s
    assert ds.QUEUE[1][0] == 2944       # 瘟疫 24s


# ══ 痛的账语义（无法判定真值，退回账）═══════════════════════════════

def test_pain_skipped_when_in_ledger():
    """账里有痛 → 跳过痛（最坏情况：驱散后账虚挂最长 24s 不重补）。"""
    tid, why = ds.decide(base_state(), dotsecs='172429', nxt=8092.0)
    assert tid == 8092, why


def test_pain_pressed_when_ledger_empty():
    """拥抱/瘟疫都在、痛账空 → 打痛。"""
    tid, why = ds.decide(base_state(), dotsecs='002429', nxt=589.0)
    assert tid == 589, why


# ══ GCD 门 ═══════════════════════════════════════════════════════

def test_gcd_blocks_all():
    """nxt==0 = GCD 中 → 一发都不打（硬按会被服务器吞）。"""
    tid, why = ds.decide(base_state(), dotsecs='000000', nxt=0.0)
    assert tid is None
    assert 'GCD' in why or '等' in why


# ══ 友善门（收紧为只认 '0'）══════════════════════════════════════

def test_friendly_blocked():
    tid, why = ds.decide(base_state(frd='1'), dotsecs='000000', nxt=589.0)
    assert tid is None
    assert '友善' in why


def test_unknown_friendliness_blocked():
    """★'?'（secret 读失败）不自动打伤害 DoT —— 收紧后的门。"""
    tid, why = ds.decide(base_state(frd='?'), dotsecs='000000', nxt=589.0)
    assert tid is None
    assert '未知' in why


def test_no_target_blocked():
    tid, why = ds.decide(base_state(frd='-', has_target=False),
                         dotsecs='000000', nxt=589.0)
    assert tid is None


# ══ 公共门 ═══════════════════════════════════════════════════════

@pytest.mark.parametrize('kw,dotsecs,needle', [
    ({'combat': False}, '000000', '脱战'),
    ({'has_target': False}, '000000', '无目标'),
    ({'dead': True}, '000000', '死亡'),
    ({'fresh': False}, '000000', 'fresh'),
    ({'src': 'BuffProbeDB'}, '000000', 'BPState'),
    ({}, '00', '账编码异常'),
    ({}, '', '账编码异常'),
    ({}, None, '账编码异常'),
])
def test_blocked_cases(kw, dotsecs, needle):
    tid, why = ds.decide(base_state(**kw), dotsecs=dotsecs, nxt=589.0)
    assert tid is None, why
    assert needle in why


def test_stale_state_blocked():
    tid, why = ds.decide(base_state(wall_ts=time.time() - 10),
                         dotsecs='000000', nxt=589.0)
    assert tid is None
    assert '陈旧' in why


def test_key_map_matches_bindings():
    """bindings-cache.wtf: 5/6/7/8 = MULTIACTIONBAR6BUTTON1..4"""
    m = {q[0]: q[1] for q in ds.QUEUE}
    assert m[589] == '5'
    assert m[2944] == '6'
    assert m[15286] == '7'
    assert m[8092] == '8'
    for k in ('5', '6', '7', '8'):
        assert k in ds.VK
