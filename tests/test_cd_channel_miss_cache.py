# -*- coding: utf-8 -*-
"""cd_channel 缺失键负缓存回归（2026-12-13）。

为什么需要：脱战时 PBRGCDLEFT/PBMBFAIL/PBUIERR/PBRMBCAST/PBRMBCD_LEARN
五键都是 None，pbread 对 miss 不缓存 → **每次** 2.1-2.4s 全表走查 →
一拍 11s+ → cd_mem 超 dot_autopress 新鲜门 → 全链回退慢路径。
负缓存是挡住这个雪崩的唯一机制；同时它必须**只**作用于这 5 个键，
否则 PBCT/PBRDotSecs 这类战斗中才有值的键一次瞬时失败就被锁，
CD 真值会整段空白。
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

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
def _reset():
    cc._MISS_CACHE.clear()
    cc._MISS_TTL = cc._MISS_TTL_IDLE
    yield
    cc._MISS_CACHE.clear()
    cc._MISS_TTL = cc._MISS_TTL_IDLE


def test_missing_key_not_rewalked_within_ttl():
    gr = FakeGr(None)
    for _ in range(20):
        assert cc._rs(gr, 'PBMBFAIL') is None
    assert gr.calls == 1, f'缺失键在 TTL 内重复走查 {gr.calls} 次（雪崩回归）'


def test_all_five_negative_keys_are_cached():
    for key in ('PBRGCDLEFT', 'PBMBFAIL', 'PBUIERR',
                'PBRMBCAST', 'PBRMBCD_LEARN'):
        assert key in cc._NEG_KEYS, f'{key} 必须启用负缓存（脱战恒 None）'
        gr = FakeGr(None)
        cc._rs(gr, key)
        cc._rs(gr, key)
        assert gr.calls == 1, f'{key} 未命中负缓存'


def test_non_negative_keys_read_through_every_tick():
    """PBCT/PBRDotSecs 等战斗中才有值的键：一次瞬时 None 不得锁住 60s。"""
    for key in ('PBCT', 'PBRDotSecs', 'PBCDPROBE', 'PBAPINAMES',
                'PBSLOTMAP', 'PBRNextSpellID', 'PBRWhy', 'PBVER',
                'PBSWDCD', 'PBSTARCD', 'PBMBCD'):
        assert key not in cc._NEG_KEYS, f'{key} 不应进负缓存（会锁死真值）'
        gr = FakeGr(None)
        cc._rs(gr, key)
        cc._rs(gr, key)
        assert gr.calls == 2, f'{key} 被负缓存截断（真值会空白）'


def test_present_value_never_negatively_cached():
    gr = FakeGr('001')
    assert cc._rs(gr, 'PBMBCD') == '001'
    assert cc._rs(gr, 'PBMBCD') == '001'
    gr2 = FakeGr(7)
    cc._rn(gr2, 'PBRMBCAST')
    assert 'PBRMBCAST' not in cc._MISS_CACHE, '非 None 不得进负缓存'


def test_cache_expires_after_ttl(monkeypatch):
    gr = FakeGr(None)
    assert cc._rs(gr, 'PBRGCDLEFT') is None
    real = cc.time.time
    monkeypatch.setattr(cc.time, 'time', lambda: real() + cc._MISS_TTL + 1)
    assert cc._rs(gr, 'PBRGCDLEFT') is None
    assert gr.calls == 2, 'TTL 到期必须重读（否则键从无到有永远读不到）'


def test_ttl_tiers():
    """脱战 TTL 必须远大于单拍耗时（实测 11s），战斗期要短以限对账延迟。"""
    assert cc._MISS_TTL_IDLE >= 30.0
    assert cc._MISS_TTL_COMBAT <= 15.0
    assert cc._MISS_TTL_COMBAT < cc._MISS_TTL_IDLE


def test_combat_edge_clears_cache():
    """开战时必须清空脱战期积累的负缓存，首拍立即重读诊断键。"""
    gr = FakeGr(None)
    cc._rs(gr, 'PBRMBCAST')
    assert 'PBRMBCAST' in cc._MISS_CACHE
    cc._MISS_CACHE.clear()          # 模拟 main 里战斗边沿的 clear
    gr.value = 7
    assert cc._rs(gr, 'PBRMBCAST') == 7
