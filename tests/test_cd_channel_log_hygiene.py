# -*- coding: utf-8 -*-
"""cd_channel 日志瘦身与轮转回归（2026-12-13）。

背景：tools/_prod_logs/cd_channel.log 累积到 260MB——每次状态变化把
PBAPINAMES（几 KB API 名单）/PBSLOTMAP（长 slot 映射串）全量打进 raw，
排障信息增益≈0，纯噪声。

只测可观察行为：截断函数的输出形状、轮转在超限时发生、未超限不动。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import cd_channel as cc   # noqa: E402


def test_brief_truncates_long_string_with_length_note():
    long = 'x' * 5000
    out = cc._brief(long)
    assert len(out) < 120, '截断后仍接近原长（瘦身失效）'
    assert 'len=5000' in out, '必须带长度标注（排障时可知原尺寸）'
    assert out.startswith('x' * 80), '前 80 字符指纹必须保留'


def test_brief_keeps_short_and_none():
    assert cc._brief(None) is None
    assert cc._brief('001') == '001'
    assert cc._brief('a' * 80) == 'a' * 80


def test_brief_does_not_mutate_source_value():
    v = 'y' * 100
    cc._brief(v)
    assert len(v) == 100, '内部比对用的原值不得被改动'


def test_rotation_moves_oversized_log_to_dot1(tmp_path):
    log = tmp_path / 'cd_channel.log'
    log.write_bytes(b'z' * (cc._LOG_MAX + 1))
    old = cc.LOG_PATH
    try:
        cc.LOG_PATH = str(log)
        cc._maybe_rotate_log()
        assert not log.exists(), '超限日志必须被轮转走'
        bak = tmp_path / 'cd_channel.log.1'
        assert bak.stat().st_size == cc._LOG_MAX + 1, '.1 必须保留最近一份'
        # 再触发一轮：.1 被覆盖，不无限累积
        log.write_bytes(b'q' * (cc._LOG_MAX + 1))
        cc._maybe_rotate_log()
        assert bak.stat().st_size == cc._LOG_MAX + 1
        assert bak.read_bytes()[:1] == b'q'
    finally:
        cc.LOG_PATH = old


def test_rotation_noop_under_limit(tmp_path):
    log = tmp_path / 'cd_channel.log'
    log.write_bytes(b'ok')
    old = cc.LOG_PATH
    try:
        cc.LOG_PATH = str(log)
        cc._maybe_rotate_log()
        assert log.exists() and log.read_bytes() == b'ok'
        assert not (tmp_path / 'cd_channel.log.1').exists()
    finally:
        cc.LOG_PATH = old
