# -*- coding: utf-8 -*-
"""cd_channel 缺失键负缓存回归（2026-12-13）。

为什么需要：脱战时 PBRGCDLEFT/PBMBFAIL/PBUIERR/PBRMBCAST/PBRMBCD_LEARN
五键都是 None，pbread 对 miss 不缓存 → 每次 2.1-2.4s 全表走查 → 一拍
11s+ → cd_mem 超 dot_autopress 新鲜门 → 全链回退慢路径。负缓存是唯一
挡住这个雪崩的机制，改动它必须被测试挡住。
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import cd_channel as cc   # noqa: E402


class FakeGr:
    """记录调用次数；返回 None 或给定值。"""

    def __init__(self, value=None):
        self.value = value
        self.calls = 0

    def read_string(self, key):
        self.calls += 1
        return self.value

    def read_number(self, key):
        self.calls += 1
        return self.value


@pytest.fixture(autouse=True)
def _clear_cache():
    cc._MISS_CACHE.clear()
    yield
    cc._MISS_CACHE.clear()


def test_missing_key_not_rewalked_within_ttl():
    gr = FakeGr(None)
    for _ in range(20):
        assert cc._rs(gr, 'PBMBFAIL') is None
    assert gr.calls == 1, f'缺失键在 TTL 内重复走查 {gr.calls} 次（雪崩回归）'


def test_present_value_never_negatively_cached():
    gr = FakeGr('001')
    assert cc._rs(gr, 'PBMBCD') == '001'
    assert cc._rs(gr, 'PBMBCD') == '001'
    assert gr.calls == 2, '非 None 不应进负缓存（必须每拍读真值）'


def test_cache_expires_after_ttl(monkeypatch):
    gr = FakeGr(None)
    assert cc._rs(gr, 'PBRGCDLEFT') is None
    real = cc.time.time
    monkeypatch.setattr(cc.time, 'time', lambda: real() + cc._MISS_TTL + 1)
    assert cc._rs(gr, 'PBRGCDLEFT') is None
    assert gr.calls == 2, 'TTL 到期必须重读（否则键从无到有永远读不到）'


def test_key_turns_present_clears_negative_entry():
    gr = FakeGr(None)
    assert cc._rs(gr, 'PBRMBCAST') is None
    gr.value = 7
    cc._MISS_CACHE.pop('PBRMBCAST', None)     # 模拟战斗边沿/重建句柄清缓存
    assert cc._rs(gr, 'PBRMBCAST') == 7
    assert 'PBRMBCAST' not in cc._MISS_CACHE


def test_ttl_longer_than_one_slow_tick():
    """五键单读实测 2.1-2.4s，合计 ~11s；TTL 必须显著大于单拍耗时，
    否则每拍全部重新走查（3s TTL 的实测失败模式）。"""
    assert cc._MISS_TTL >= 30.0
