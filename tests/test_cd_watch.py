"""cd_watch.snapshot 单测：动作条键位 CD 监控（2026-12-04 增量100 键位定案）。

键位：5=灭 6=瘟疫 7=拥抱 8=震爆 9=星辰碎片 0=鞭子
通道：账(瘟疫/拥抱) / PBSWDCD(灭) / GCD(震爆/鞭子) / 无(星辰碎片)

重点教训：
  · 脱战 nxt=0 是「未决策」不是「GCD 中」——不能报 GCD 忙（曾假阳性）
  · PBSWDCD 三种空要分开：未导出 / API缺失("--") / 机密(999)
  · 账编码异常不该让整个快照崩掉，其余通道照常出
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cd_watch  # noqa: E402


def _state(**kw):
    st = {
        'wall_ts': time.time(),
        'src': 'BPState',
        'fresh': True,
        'dead': False,
        'combat': False,
        'has_target': False,
        'frd': '-',
        'mana': 3520.0,
    }
    st.update(kw)
    return st


class _FakeGR:
    """假 GlobalReader：只响应 read_string('PBSWDCD')。"""
    def __init__(self, val=None):
        self._val = val

    def read_string(self, name):
        if name == 'PBSWDCD':
            return self._val
        return None


@pytest.fixture
def patch(monkeypatch):
    def _apply(st=None, dotsecs='000000', nxt=0.0, harm=0.0, swd=None):
        st = st if st is not None else _state()
        monkeypatch.setattr(cd_watch, 'read_state', lambda: st)
        monkeypatch.setattr(cd_watch, 'read_ledger',
                            lambda box: (dotsecs, nxt, harm))
        box = [_FakeGR(swd), 0]
        return box
    return _apply


# ══ 键位映射 ══════════════════════════════════════════════════════

def test_key_map_is_2026_12_04_final():
    """用户定案：5灭 6瘟疫 7拥抱 8震爆 9星辰碎片 0鞭子。"""
    assert cd_watch.KEYS['灭']['key'] == '5'
    assert cd_watch.KEYS['瘟疫']['key'] == '6'
    assert cd_watch.KEYS['拥抱']['key'] == '7'
    assert cd_watch.KEYS['震爆']['key'] == '8'
    assert cd_watch.KEYS['星辰碎片']['key'] == '9'
    assert cd_watch.KEYS['鞭子']['key'] == '0'
    assert set(cd_watch.SHOW_ORDER) == set(cd_watch.KEYS)


def test_no_pain_key_anymore():
    """痛已不在键位上（旧口径 5=痛 作废），不应出现在监控键里。"""
    assert '痛' not in cd_watch.KEYS


# ══ 灭：PBSWDCD 三种空状态必须分开 ═════════════════════════════════

def test_swd_unexported(patch):
    box = patch(_state(), '000000', 0.0, swd=None)
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is None
    assert '未导出' in m['note']


def test_swd_api_missing(patch):
    """'--' = 通道已导出但 API 缺失 → 不能提示用户再 /reload。"""
    box = patch(_state(), '000000', 0.0, swd='--')
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is None
    assert 'API' in m['note'] or '缺失' in m['note']
    assert 'reload' not in m['note'].lower()


def test_swd_secret_999_is_unknown_not_ready(patch):
    """999 = 机密不可读 → 必须是 None，「0秒可放」是谎报。"""
    box = patch(_state(), '000000', 0.0, swd='999')
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is None
    assert m['cd_left'] is None
    assert '机密' in m['note']


def test_swd_ready_zero(patch):
    box = patch(_state(), '000000', 0.0, swd='000')
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is True
    assert m['cd_left'] == 0


def test_swd_counting_down(patch):
    box = patch(_state(), '000000', 0.0, swd='012')
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is False
    assert m['cd_left'] == 12
    assert '12' in m['note']


# ══ 瘟疫 / 拥抱：账即 CD 真值 ═════════════════════════════════════

def test_plague_embrace_from_ledger(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'), '172321', 8092.0)
    s = cd_watch.snapshot(box)
    assert s['skills']['瘟疫']['cd_left'] == 23
    assert s['skills']['瘟疫']['ready'] is False
    assert s['skills']['拥抱']['cd_left'] == 21
    assert s['skills']['拥抱']['ready'] is False


def test_plague_embrace_ready(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'), '170000', 2944.0)
    s = cd_watch.snapshot(box)
    assert s['skills']['瘟疫']['ready'] is True
    assert s['skills']['拥抱']['ready'] is True


# ══ GCD 判定（只认战斗中+有目标）══════════════════════════════════

def test_gcd_not_guessed_out_of_combat(patch):
    """★脱战 nxt=0 是「未决策」，报 GCD 忙是假阳性（曾发生过）。"""
    box = patch(_state(combat=False, has_target=False), '000000', 0.0)
    s = cd_watch.snapshot(box)
    assert 'GCD 未知' in s['gcd']
    assert s['skills']['震爆']['ready'] is True
    assert s['skills']['鞭子']['ready'] is True


def test_gcd_active_in_combat(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'), '000000', 0.0)
    s = cd_watch.snapshot(box)
    assert s['gcd'] == 'GCD 中'
    assert s['skills']['震爆']['ready'] is False
    assert s['skills']['鞭子']['ready'] is False


def test_gcd_over_when_nxt_names_skill(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'), '000000', 589.0)
    s = cd_watch.snapshot(box)
    assert s['skills']['震爆']['ready'] is True


# ══ 星辰碎片：无通道要如实标 ═══════════════════════════════════════

def test_star_shard_has_no_channel(patch):
    box = patch(_state(), '000000', 0.0)
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is None
    assert m['cd_left'] is None
    assert '无通道' in m['src']


# ══ 账编码异常：不崩，其余通道照常 ═════════════════════════════════

@pytest.mark.parametrize('bad', ['', '00', 'v12|20583.8', None, 'abcdef'])
def test_bad_ledger_does_not_break_snapshot(patch, bad):
    box = patch(_state(combat=True, has_target=True, frd='0'), bad, 0.0, swd='005')
    s = cd_watch.snapshot(box)
    # 账坏 → 瘟疫/拥抱 标不可判
    assert s['skills']['瘟疫']['ready'] is None
    assert s['skills']['拥抱']['ready'] is None
    # 但灭（PBSWDCD 通道）照常出值
    assert s['skills']['灭']['cd_left'] == 5
