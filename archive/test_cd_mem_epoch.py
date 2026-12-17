# -*- coding: utf-8 -*-
"""cd_mem_dbl.judge_epoch_jump 单测：纪元跳变闸门。

背景（真实事故 2026-12-05 06:2x-06:5x）：watchH 共 14 次「纪元跳变采纳」，
每次 +90~300s，采纳后 gt_now 一路缩水 → 真帧 left>dur+3 被丢、known 被短
gt 清窗 → 关机产物 cd_mem.json 成 spells={} pairs=0（冷却真值全丢）。
根因：冷扫每拍把陈旧残留对当「新施放」→ med 恒比 cur 大一个冷扫周期。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cd_mem_dbl as C  # noqa: E402


def test_small_drift_is_tracked_not_adopted():
    v, d = C.judge_epoch_jump(1796423500.0, 1796423490.0, agree=99)
    assert v == 'track'


def test_continuous_drift_rejected():
    """★回归：无 tape 复核的小步连续漂移（90~300s）= 表噪声，必须拦。"""
    for jump in (90.3, 91.0, 156.4, 250.0, 299.0):
        v, d = C.judge_epoch_jump(1796423500.0 + jump, 1796423500.0, agree=52)
        assert v == 'noise', f'jump={jump} 应判噪声'


def test_continuous_drift_rejected_with_wall():
    """★watch() 实际调用路径（wall 恒传）：噪声且 gt 充裕时也不得采纳。"""
    for jump in (90.3, 156.4, 299.0):
        cur = 5000.0
        med = cur + jump            # 新纪元疑似（比 cur 大）
        wall = med + 100.0          # gt=100s 充裕，不靠 gt 死区也得拦
        v, d = C.judge_epoch_jump(med, cur, agree=52, wall=wall)
        assert v == 'noise', f'jump={jump} 应判噪声（watch 路径）'
        assert '漂移' in d


def test_reload_style_jump_adopted():
    """/reload → GetTime 归零 → epoch 一次性跳几千秒 = 真事件。"""
    v, d = C.judge_epoch_jump(1796423500.0 + 9000, 1796423500.0, agree=3)
    assert v == 'adopt'


def test_tape_anchor_confirm_adopts():
    """tape 瘟疫回执 ↔ 最新 plague start 硬对应复核通过 → 采纳。"""
    wall_anchor = 1796423500.0
    plague_start = 5000.0
    med = wall_anchor - plague_start
    v, d = C.judge_epoch_jump(med, med - 200.0, agree=52,
                              tape_anchor=wall_anchor,
                              plague_newest=plague_start)
    assert v == 'adopt'


def test_tape_anchor_mismatch_still_noise():
    v, d = C.judge_epoch_jump(1796423500.0 + 150, 1796423500.0, agree=52,
                              tape_anchor=1796423500.0, plague_newest=5000.0)
    assert v == 'noise'


def test_first_calibration():
    v, d = C.judge_epoch_jump(1796423500.0, None, agree=5)
    assert v == 'adopt'


def test_gt_deadzone_blocks_adopt():
    """采纳后 gt 逼近 0（纪元不合理）→ 噪声，不得放行。"""
    wall = 1796423500.0
    v, d = C.judge_epoch_jump(wall - 5.0, wall - 500.0, agree=52, wall=wall)
    assert v == 'noise'


def test_negative_jump_reload_adopted():
    """/reload 后 tape/内存里旧的高 gt 对会让 med 反向大幅跳 → 也是真事件。"""
    v, d = C.judge_epoch_jump(1796423500.0 - 9000.0, 1796423500.0, agree=3)
    assert v == 'adopt'
