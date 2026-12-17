# -*- coding: utf-8 -*-
"""buff_keeper 友善目标门（frd gate）适用范围回归测试。

背景（2026-12-11 实锤，tools/_prod_logs/keeper.log 00:36:25→00:39:16）：
  心灵之火（纯自身 buff）被 frd=1 门连跳 ~15 轮，T0→T2 全链路 170s——
  用户体感「不补buff」。修法：门只约束会落在目标身上的单体友善 buff
  （神圣之灵/韧/暗影防护），心火豁免（_FRD_GATE）。
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))

import buff_keeper as bk


def test_frd_gate_covers_target_landing_buffs():
    # 神圣之灵 / 真言术：韧 / 暗影防护：单体友善 buff，目标友方时会落在目标身上
    assert {2791, 19852, 976} <= bk._FRD_GATE


def test_frd_gate_excludes_self_only_buffs():
    # 心灵之火：纯自身 buff，目标是谁都落在自己身上——受门=白等（170s 实锤）
    assert 8914 not in bk._FRD_GATE


def test_frd_gate_members_are_real_buffs():
    # 防拼写/漂移：门内成员必须都是 KEYMAP/ORDER 里的真实 buff id
    assert bk._FRD_GATE <= set(bk.KEYMAP)
    assert bk._FRD_GATE <= set(bk.ORDER)
