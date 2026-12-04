# -*- coding: utf-8 -*-
"""auto_rotator.decide 单测：翻页决策（只翻已冷却好的页）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import auto_rotator  # noqa: E402


def E(left, dur=30.0):
    return {'left': left, 'dur': dur}


def test_priority_plague_first():
    assert auto_rotator.decide(
        {'瘟疫': E(0), '拥抱': E(0), '灭': E(0)}) == '瘟疫'


def test_priority_embrace_when_plague_on_cd():
    assert auto_rotator.decide({'瘟疫': E(10), '拥抱': E(0)}) == '拥抱'


def test_rest_by_left_asc():
    """灭/震爆/星辰按 left 升序（都需已冷却好 left≤0.4）。"""
    s = {'瘟疫': E(20), '拥抱': E(25),
         '震爆': E(0.2), '灭': E(0.1), '星辰碎片': E(0.3)}
    assert auto_rotator.decide(s) == '灭'          # 升序最小者先
    s2 = {'瘟疫': E(20), '拥抱': E(25),
          '震爆': E(0.1), '灭': E(0.2), '星辰碎片': E(0.3)}
    assert auto_rotator.decide(s2) == '震爆'


def test_rest_not_ready_filtered():
    """未冷却好的 rest 成员不参与（灭 left=1 不可放）。"""
    s = {'瘟疫': E(20), '拥抱': E(25),
         '震爆': E(0.1), '灭': E(1), '星辰碎片': E(0.3)}
    assert auto_rotator.decide(s) == '震爆'


def test_all_on_cd_returns_none():
    """★全在 CD → 待命不预翻（防预翻页偷用户的 R）。"""
    s = {'瘟疫': E(20), '拥抱': E(25),
         '灭': E(10), '震爆': E(5), '星辰碎片': E(8)}
    assert auto_rotator.decide(s) is None


def test_missing_entries_tolerated():
    assert auto_rotator.decide({}) is None
    assert auto_rotator.decide({'灭': E(0)}) == '灭'
