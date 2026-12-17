# -*- coding: utf-8 -*-
"""prod_status 世界态判据回归（2026-12-13）。

背景：12-13 两次停摆都是「角色退回角色选择界面」——进程全 ALIVE、Lua 全局表为空，
旧口径只看进程列 → 全绿假象，靠截图才发现。world_state() 用 pbread 读插件全局
（PBVER/PBRVER/PBBOOT）作世界态真值：全不可读 = 不在世界（硬红）。

只测语义边界，不接触真游戏：注入假的 uncensor_truth / pbread 模块。
"""
from __future__ import annotations

import os
import sys
import types

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import prod_status as ps   # noqa: E402


class _FakeReader:
    """按 values 返回 read_string；raise_on_init 模拟句柄建不起来。"""

    def __init__(self, pid, values=None, raise_on_init=False):
        if raise_on_init:
            raise AssertionError('OpenProcess 失败 pid=' + str(pid))
        self.values = values or {}
        self.k32 = types.SimpleNamespace(CloseHandle=lambda h: None)
        self.h = 1

    def read_string(self, name):
        return self.values.get(name)


def _patch(monkeypatch, wow_pid, reader_factory):
    ut = types.ModuleType('uncensor_truth')
    ut.wow_pid = lambda: wow_pid
    monkeypatch.setitem(sys.modules, 'uncensor_truth', ut)
    pb = types.ModuleType('pbread')
    pb.GlobalReader = reader_factory
    monkeypatch.setitem(sys.modules, 'pbread', pb)


def test_no_game_is_not_red(monkeypatch):
    _patch(monkeypatch, 0, _FakeReader)
    pid, in_world, detail = ps.world_state()
    assert (pid, in_world) == (0, None), '无游戏必须返回 in_world=None（维护期不算红）'
    assert '无游戏' in detail


def test_readable_plugin_global_means_in_world(monkeypatch):
    _patch(monkeypatch, 27220,
           lambda pid: _FakeReader(pid, {'PBVER': 'ceil-cd-2'}))
    pid, in_world, detail = ps.world_state()
    assert (pid, in_world) == (27220, True)
    assert detail == 'PBVER'


def test_all_globals_missing_means_not_in_world(monkeypatch):
    """角色选择界面：进程在、但 PBVER/PBRVER/PBBOOT 全读不到 → False。"""
    _patch(monkeypatch, 27220, lambda pid: _FakeReader(pid, {}))
    pid, in_world, detail = ps.world_state()
    assert (pid, in_world) == (27220, False)
    assert '均不可读' in detail


def test_reader_init_failure_means_not_in_world(monkeypatch):
    _patch(monkeypatch, 27220,
           lambda pid: _FakeReader(pid, raise_on_init=True))
    pid, in_world, detail = ps.world_state()
    assert (pid, in_world) == (27220, False)
    assert 'GlobalReader 失败' in detail


def test_missing_is_red_soft_vs_hard():
    """★2026-12-13 latency_probe 入表但只在测量窗口开：无进程=NOT-RUN 不判红；
    keeper 这类常驻组件无进程仍是硬红 DEAD。"""
    assert ps.missing_is_red('latency_probe', []) is False
    assert ps.missing_is_red('keeper', []) is True
    assert ps.missing_is_red('latency_probe', [1234]) is False
    assert ps.missing_is_red('uncensor', []) is False
    assert 'latency_probe' in ps.PROCS


def test_latency_sample_note_reads_stream(tmp_path, monkeypatch):
    """latency_sample_note 报条数+最后变化时刻，不判红；缺文件也不抛。"""
    import json as _j
    import time as _t
    p = tmp_path / 'latency_samples.jsonl'
    p.write_text(_j.dumps({'nxt': 0, 'wall': _t.time() - 42.0}) + '\n'
                 + _j.dumps({'nxt': 589, 'wall': _t.time() - 5.0}) + '\n',
                 encoding='utf-8')
    monkeypatch.setattr(ps, 'HERE', str(tmp_path))
    note = ps.latency_sample_note()
    assert '样本 2 条' in note
    assert '最后变化' in note
    (tmp_path / 'latency_samples.jsonl').unlink()
    assert ps.latency_sample_note() == '无 samples 文件'
