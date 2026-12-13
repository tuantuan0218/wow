# -*- coding: utf-8 -*-
"""buffprobe_live L=None 守卫回归（2026-12-13）。

症状：GlobalReader 建在 L=None 上时 poll_once 抛 TypeError，fail_streak
无限累计刷屏「读取失败（连续 N）」，日志看不出实际已恢复。守卫要求：
L=None 的 reader 不被缓存，下一拍重新 attach。

只测可观察行为：假 GlobalReader 返回 L=None 时，main 循环不进入 poll、
不缓存该 reader（下拍重建）。用短时长驱动真实 main() 的首拍路径。
"""
from __future__ import annotations

import os
import sys
import types

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)

import buffprobe_live as bp   # noqa: E402


class FakeGr:
    built = []

    def __init__(self, pid):
        self.pid = pid
        self.L = None          # 登录竞速期：找不到 Lua state
        self._cache = {}
        FakeGr.built.append(self)

    def refresh(self):
        return False


@pytest.fixture
def fake_env(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['buffprobe_live.py', '60'])
    monkeypatch.setattr(bp, 'find_wow_pid', lambda: 12345)
    fake_mod = types.SimpleNamespace(GlobalReader=FakeGr)
    fake_bp = types.SimpleNamespace()
    import bp_tape  # noqa: F401  真模块存在，仅防 import 失败
    monkeypatch.setitem(sys.modules, 'pbread', fake_mod)
    monkeypatch.setattr(bp, 'POLL', 0.0)
    monkeypatch.setattr(bp.time, 'sleep', lambda s: None)
    logs = []
    monkeypatch.setattr(bp, 'log', logs.append)
    return logs


def test_l_none_reader_not_cached_next_tick_reattaches(fake_env, monkeypatch):
    """L=None 时不得缓存 reader：下一拍必须重新构造 GlobalReader。"""
    # 只跑两拍：dur 传不进 while 条件（t0 起 0 秒即退出）……改用直接计数
    calls = {'n': 0}
    real_find = bp.find_wow_pid

    def exit_after_two_ticks():
        calls['n'] += 1
        if calls['n'] > 2:
            raise KeyboardInterrupt   # 跳出 while（外层 except 会 gr=None，无妨）
        return real_find()

    monkeypatch.setattr(bp, 'find_wow_pid', exit_after_two_ticks)
    # poll_once 一旦被调用即视为守卫失效
    monkeypatch.setattr(bp, 'poll_once',
                        lambda gr, last_gt=None: pytest.fail('L=None 时不得进入 poll_once'))
    with pytest.raises(KeyboardInterrupt):
        bp.main()
    assert len(FakeGr.built) >= 2, f'L=None 守卫失效：仅构建了 {len(FakeGr.built)} 次 reader（被缓存了）'
    assert all(not g.L for g in FakeGr.built)


def test_l_none_does_not_write_state_or_poll(fake_env, monkeypatch):
    """L=None 拍：不写 state 文件、不触发 poll_once 的 TypeError 路径。"""
    writes = []
    monkeypatch.setattr(bp, 'write_atomic', lambda rec: writes.append(rec))
    monkeypatch.setattr(bp, 'poll_once',
                        lambda gr, last_gt=None: pytest.fail('不得 poll'))
    # 一拍后退出
    n = {'i': 0}

    def one_tick():
        n['i'] += 1
        if n['i'] > 1:
            raise KeyboardInterrupt
        return 12345

    monkeypatch.setattr(bp, 'find_wow_pid', one_tick)
    with pytest.raises(KeyboardInterrupt):
        bp.main()
    assert writes == []
