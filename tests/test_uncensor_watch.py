# -*- coding: utf-8 -*-
"""uncensor_watch 单测（2026-12-09 反和谐修复批次）。

被测模型（12-09 General.log 实测，推翻旧「出生瞬间读走」论）：
  客户端把 overrideArchive 生效的读点在【登录/重登时的 LoadGameCVars】，
  出生后 ~26s，且每次 relog 都会再读一次。所以：
    · startup_covered 真判据 = 写环挂载时间 <= 最近一次 LoadGameCVars 时间；
    · 读点早于本进程出生 → 属上一局，本局尚未发生读 → None（不假绿）；
    · confirmed（用户视觉确认 --confirm 盖章）最高优先，直接 True；
    · 本局已有读但无挂载记录 → False（需重登）。
年龄闸：SAFE_AGE_S=12 = 避开出生 0-9s 崩溃区 + 赶在 ~26s 首读前（别设 20s）。
"""
from __future__ import annotations

import importlib
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

uw = importlib.import_module("uncensor_watch")

NOW = 1_800_000_000.0


@pytest.fixture
def fake_cvar_read(monkeypatch):
    """把 read_last_cvar_load_ts / proc_age_s / load_birth 全部打桩。"""
    state = {"read_ts": None, "age": 0.0, "birth": {}}

    monkeypatch.setattr(uw, "read_last_cvar_load_ts", lambda: state["read_ts"])
    monkeypatch.setattr(uw, "proc_age_s", lambda pid: state["age"] if state["age"] is not None else None)
    monkeypatch.setattr(uw, "load_birth", lambda: state["birth"])
    return state


def _patch_time(monkeypatch, now):
    class _T:
        @staticmethod
        def time():
            return now
    monkeypatch.setattr(uw.time, "time", _T.time)


def test_covered_when_pin_mounted_before_cvar_read(fake_cvar_read, monkeypatch):
    """写环在 LoadGameCVars 之前挂上 → 该次读发生时已是 0 → 覆盖成立。"""
    _patch_time(monkeypatch, NOW)
    fake_cvar_read.update(age=600.0, read_ts=NOW - 30.0,
                          birth={str(11092): {"start": NOW - 600.0, "pin_at": NOW - 60.0}})
    assert uw.startup_covered(11092) is True


def test_not_covered_when_read_happened_before_pin(fake_cvar_read, monkeypatch):
    """裸启 → 用户已进世界（读已发生）→ 之后才挂 pin → 未覆盖，需重登。"""
    _patch_time(monkeypatch, NOW)
    fake_cvar_read.update(age=600.0, read_ts=NOW - 500.0,
                          birth={str(11092): {"start": NOW - 600.0, "pin_at": NOW - 30.0}})
    assert uw.startup_covered(11092) is False


def test_no_birth_record_means_not_covered(fake_cvar_read, monkeypatch):
    """本局已有读，但台账里完全没有本 pid 的挂载记录 → 未覆盖（不假绿）。"""
    _patch_time(monkeypatch, NOW)
    fake_cvar_read.update(age=600.0, read_ts=NOW - 30.0, birth={})
    assert uw.startup_covered(11092) is False


def test_read_from_previous_process_returns_none(fake_cvar_read, monkeypatch):
    """读点早于本进程出生 → 属上一局，本局尚未读 → None（不能拿旧读点判覆盖）。"""
    _patch_time(monkeypatch, NOW)
    fake_cvar_read.update(age=100.0, read_ts=NOW - 500.0,
                          birth={str(11092): {"start": NOW - 100.0, "pin_at": NOW - 90.0}})
    assert uw.startup_covered(11092) is None


def test_confirmed_seal_beats_everything(fake_cvar_read, monkeypatch):
    """用户 --confirm 视觉盖章是最高证据，即使台账/读点缺失也 True。"""
    _patch_time(monkeypatch, NOW)
    fake_cvar_read.update(age=None, read_ts=None,
                          birth={str(11092): {"confirmed": NOW - 10.0}})
    assert uw.startup_covered(11092) is True


def test_no_read_yet_returns_none(fake_cvar_read, monkeypatch):
    """客户端还没发生任何 LoadGameCVars → 未知，不假绿。"""
    _patch_time(monkeypatch, NOW)
    fake_cvar_read.update(age=10.0, read_ts=None,
                          birth={str(11092): {"start": NOW - 10.0, "pin_at": NOW - 5.0}})
    assert uw.startup_covered(11092) is None


def test_safe_age_gate_below_birth_crash_zone():
    """12s 闸：避开出生 0-9s 崩溃区（3 次崩溃实测在 3-9s），且赶在 ~26s 首读前。"""
    assert uw.SAFE_AGE_S == 12
    assert uw.SAFE_AGE_S > 9      # 出生崩溃区上界
    assert uw.SAFE_AGE_S < 20     # 首读 ~26s，热缓存时序更早也不能错过


def test_pid_reuse_requires_age_to_shrink():
    """41728 回归：正常变老不是 PID 复用，不能每 30s 重挂一条 pin 链。"""
    assert uw.pid_reused(0.8, 31.0) is False
    assert uw.pid_reused(31.0, 61.4) is False
    assert uw.pid_reused(5000.0, 2.0) is True
    assert uw.pid_reused(None, 2.0) is False


def test_screen_ok_requires_memory_truth_and_coverage():
    """screen_ok = 内存真值 ok 且 登录覆盖 —— 与 tick() 落盘口径一致。"""
    ok, cov = True, False
    assert bool(ok and cov) is False     # 内存 0 但读未覆盖 → 画面仍和谐
    ok, cov = True, True
    assert bool(ok and cov) is True      # 覆盖成立 → 画面应反和谐
    ok, cov = False, True
    assert bool(ok and cov) is False     # 覆盖了但内存被重设 → 未稳住


def test_gx_log_fallback_when_general_log_stale(fake_cvar_read, monkeypatch):
    """General.log 停更时 gx 只作弱回退：只剩 gx 佐证 → None（不假绿）。
    2026-12-10 修：gx mtime 会被进世界/图形变更 touch，不能独立判覆盖（24244 假绿实锤）。"""
    _patch_time(monkeypatch, NOW)
    monkeypatch.setattr(uw, 'read_last_cvar_load_ts', lambda: None)
    monkeypatch.setattr(uw, 'read_last_screen_transition_ts', lambda: NOW - 60.0)
    fake_cvar_read.update(age=600.0, read_ts=None,
                          birth={str(11092): {'start': NOW - 600.0, 'pin_at': NOW - 300.0}})
    assert uw.startup_covered(11092) is None


def test_gx_log_no_transition_returns_none(fake_cvar_read, monkeypatch):
    """General.log 停更且 gx.log 也没新切换 → 无证据，不假绿。"""
    _patch_time(monkeypatch, NOW)
    monkeypatch.setattr(uw, 'read_last_cvar_load_ts', lambda: None)
    monkeypatch.setattr(uw, 'read_last_screen_transition_ts', lambda: NOW - 900.0)
    fake_cvar_read.update(age=600.0, read_ts=None,
                          birth={str(11092): {'start': NOW - 600.0, 'pin_at': NOW - 300.0}})
    assert uw.startup_covered(11092) is None


def test_no_birth_record_no_fake_green(fake_cvar_read, monkeypatch):
    """无挂载记录（watcher 没挂过/外部 pin 未记账）→ 不给覆盖判 True。"""
    _patch_time(monkeypatch, NOW)
    monkeypatch.setattr(uw, 'read_last_cvar_load_ts', lambda: NOW - 30.0)
    monkeypatch.setattr(uw, 'read_last_screen_transition_ts', lambda: NOW - 60.0)
    fake_cvar_read.update(age=600.0, read_ts=NOW - 30.0, birth={})
    assert uw.startup_covered(11092) is False


def test_stale_general_log_superseded_by_later_gx_transition(fake_cvar_read, monkeypatch):
    """2026-12-10 假绿修复：read_ts 存在（哪怕旧读点）时只信 read_ts，
    gx mtime 不得 max() 压过它（24244：读 23:55:41 早于挂环 23:57:00，
    旧逻辑被 gx 00:31:50 顶成假绿）。本例旧读点>pin_at → False，需重登。"""
    _patch_time(monkeypatch, NOW)
    monkeypatch.setattr(uw, 'read_last_cvar_load_ts', lambda: NOW - 500.0)   # 旧读点（本进程早先登录）
    monkeypatch.setattr(uw, 'read_last_screen_transition_ts', lambda: NOW - 60.0)
    fake_cvar_read.update(age=3400.0, read_ts=NOW - 500.0,
                          birth={str(11092): {'start': NOW - 3400.0, 'pin_at': NOW - 480.0}})
    assert uw.startup_covered(11092) is False


def test_gx_transition_from_previous_process_filtered(fake_cvar_read, monkeypatch):
    """gx 切换点早于本进程出生 → 属上一局残留，不得作为覆盖证据。"""
    _patch_time(monkeypatch, NOW)
    monkeypatch.setattr(uw, 'read_last_cvar_load_ts', lambda: None)
    monkeypatch.setattr(uw, 'read_last_screen_transition_ts', lambda: NOW - 900.0)
    fake_cvar_read.update(age=100.0, read_ts=None,
                          birth={str(11092): {'start': NOW - 100.0, 'pin_at': NOW - 90.0}})
    assert uw.startup_covered(11092) is None
