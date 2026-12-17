# -*- coding: utf-8 -*-
"""dot_check 判读层离线测试：不碰游戏进程，只测纯函数。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import dot_check  # noqa: E402


def test_parse_dotsecs() -> None:
    assert dot_check.parse_dotsecs("122430") == (12, 24, 30)
    assert dot_check.parse_dotsecs("000000") == (0, 0, 0)
    assert dot_check.parse_dotsecs("00000") is None
    assert dot_check.parse_dotsecs("00000a") is None
    assert dot_check.parse_dotsecs(None) is None


def test_target_dots_distinguishes_no_target_and_all_missing() -> None:
    ok_bp = {"tgtdots": "589=1;2944=0;15286=0;", "has_target": True}
    state, m = dot_check.target_dots(ok_bp)
    assert state == "ok"
    assert m == {589: True, 2944: False, 15286: False}

    no_tgt = {"tgtdots": "589=0;2944=0;15286=0;", "has_target": False}
    assert dot_check.target_dots(no_tgt) == ("no_target", {589: False, 2944: False, 15286: False})

    assert dot_check.target_dots({"tgtdots": "", "has_target": True})[0] == "no_channel"
    assert dot_check.target_dots(None)[0] == "no_channel"


def _bpstate_v10(tseen: str, tgtdots: str = "589=0;2944=0;15286=0;",
                  has_target: str = "1", tfilter: str = "1") -> str:
    return ("v10|1.0|0|0|0|0|3541|3541|2717|2717|0|0|"
            f"心灵之火;|{tseen}|{tgtdots}|{has_target}|{tfilter}")


def test_real_bpstate_string_reaches_probe_context() -> None:
    # 必须用 parse_bpstate 的真实返回（tseen=字符串），不能手写 list。
    bp = dot_check.bpstate_fields(_bpstate_v10("暗言术：痛;"))
    assert isinstance(bp["tseen"], str)
    assert dot_check.probe_context(bp) == ("read", ["暗言术：痛"], "1")


def test_real_bpstate_err_string_is_not_truth() -> None:
    bp = dot_check.bpstate_fields(_bpstate_v10("[ERR:secret value]"))
    assert dot_check.probe_context(bp)[0] == "err"
    assert dot_check.target_dots(bp)[0] == "ok"  # 字段可解析，但渲染层必须拦 ERR


def test_real_bpstate_empty_is_not_mislabeled_as_filter_read() -> None:
    bp = dot_check.bpstate_fields(_bpstate_v10("", tfilter="0"))
    assert dot_check.probe_context(bp) == ("empty", None, "0")


def test_probe_context_distinguishes_err_read_empty() -> None:
    assert dot_check.probe_context({"tseen": ["暗言术：痛"], "tfilter": "1"}) == (
        "read", ["暗言术：痛"], "1")
    assert dot_check.probe_context({"tseen": ["[ERR:secret]"], "tfilter": "1"})[0] == "err"
    assert dot_check.probe_context({"tseen": [], "tfilter": "0"})[0] == "empty"
    assert dot_check.probe_context({"tseen": None, "tfilter": None})[0] == "unknown"


def test_classify_channels_and_states() -> None:
    assert dot_check.classify({"err": "x", "bp": None})[0] == "CHANNEL_DEAD"
    assert dot_check.classify({"err": "", "bp": None})[0] == "NO_BPSTATE"
    base = {"err": "", "next": 0, "trio": (0, 0, 0), "dotsecs_raw": "000000"}
    assert dot_check.classify({**base, "bp": {"dead": True, "combat": True}})[0] == "DEAD"
    assert dot_check.classify({**base, "bp": {"dead": False, "combat": False}})[0] == "OOC"
    ok_bp = {"dead": False, "combat": True}
    assert dot_check.classify({**base, "bp": ok_bp, "next": 589})[0] == "JUDGEABLE"
    assert dot_check.classify({**base, "bp": ok_bp, "next": 0})[0] == "NO_TARGET"
