"""cd_watch.snapshot 单测：动作条键位 CD 监控（2026-12-04 CD 判断问题定案）。

键位真义（SLOTDUMP/SLOTBARS/宏缓存实锤）：键 5-0 = 翻页宏（/changeactionbar N），
翻页后 R（ACTIONBUTTON7）施放该页旋转技能：
  5→页1灭(1309633) 6→页2瘟疫(19278) 7→页3拥抱(15286)
  8→页4震爆(10945) 9→页5星辰碎片(19303) 0→页6鞭子宏(引导)

通道：账(瘟疫/拥抱) / PBSWDCD(灭) / PBMBCD(震爆) / PBSTARCD(星辰) / GCD(鞭子)

重点教训：
  · 脱战 nxt=0 是「未决策」不是「GCD 中」——不能报 GCD 忙（曾假阳性）
  · 法术层四态要分开：未导出 / "--"=API缺失 / "-"=未解析到 / 999=机密
    （混了会让「API 缺失」误导用户反复 /reload；999 谎报成 0 秒可放更毒）
  · 账编码异常不该让整个快照崩掉，其余通道照常出
  · 服务端换过 spellID（灭 1309595→1309633）——不存在 ID 恒 000 = 假可放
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
    """假 GlobalReader：strings/responds read_string，numbers 响应 read_number。"""

    def __init__(self, strings=None, numbers=None):
        self._s = strings or {}
        self._n = numbers or {}

    def read_string(self, name):
        return self._s.get(name)

    def read_number(self, name):
        return self._n.get(name)


@pytest.fixture
def patch(monkeypatch):
    def _apply(st=None, dotsecs='000000', nxt=0.0, harm=0.0,
               strings=None, numbers=None):
        st = st if st is not None else _state()
        monkeypatch.setattr(cd_watch, 'read_state', lambda: st)
        monkeypatch.setattr(cd_watch, 'read_ledger',
                            lambda box: (dotsecs, nxt, harm))
        # ★环境隔离：产线 cd_mem.json（内存冷却帧）不得泄漏进测试
        monkeypatch.setattr(cd_watch, 'read_cd_mem', lambda max_age=5.0: None)
        return [_FakeGR(strings, numbers), 0]
    return _apply


# ══ 键位映射（翻页方案 + 服务端真 ID）══════════════════════════════

def test_key_map_is_2026_12_04_final():
    """5灭 6瘟疫 7拥抱 8震爆 9星辰碎片 0鞭子（翻页宏，R=页内施法键）。"""
    assert cd_watch.KEYS['灭']['key'] == '5'
    assert cd_watch.KEYS['瘟疫']['key'] == '6'
    assert cd_watch.KEYS['拥抱']['key'] == '7'
    assert cd_watch.KEYS['震爆']['key'] == '8'
    assert cd_watch.KEYS['星辰碎片']['key'] == '9'
    assert cd_watch.KEYS['鞭子']['key'] == '0'
    assert set(cd_watch.SHOW_ORDER) == set(cd_watch.KEYS)


def test_server_true_spell_ids():
    """服务端真 ID（SLOTDUMP 实证；灭旧 1309595 已失效——不存在 ID 恒 000 假可放）。"""
    assert cd_watch.KEYS['灭']['ids'] == [1309633]
    assert cd_watch.KEYS['瘟疫']['ids'] == [19278]
    assert cd_watch.KEYS['拥抱']['ids'] == [15286]
    assert cd_watch.KEYS['震爆']['ids'] == [10945]
    assert cd_watch.KEYS['星辰碎片']['ids'] == [19303]
    assert cd_watch.KEYS['鞭子']['ids'] == [17313]
    assert 1309595 not in cd_watch.KEYS['灭']['ids']


def test_no_pain_key_anymore():
    """痛不在监控键里（旧口径 5=痛 作废）。"""
    assert '痛' not in cd_watch.KEYS


# ══ 灭：PBSWDCD 四态 ══════════════════════════════════════════════

def test_swd_unexported(patch):
    box = patch(strings={})
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is None
    assert '未导出' in m['note']


def test_swd_api_missing(patch):
    """'--' = 通道已导出但 API 缺失 → 不能提示用户再 /reload。"""
    box = patch(strings={'PBSWDCD': '--'})
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is None
    assert 'API' in m['note'] or '缺失' in m['note']
    assert 'reload' not in m['note'].lower()


def test_swd_secret_999_is_unknown_not_ready(patch):
    """999 = 机密不可读 → 必须是 None，「0秒可放」是谎报。"""
    box = patch(strings={'PBSWDCD': '999'})
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is None
    assert m['cd_left'] is None
    assert '机密' in m['note']


def test_swd_ready_zero(patch):
    box = patch(strings={'PBSWDCD': '000'})
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is True
    assert m['cd_left'] == 0


def test_swd_counting_down(patch):
    box = patch(strings={'PBSWDCD': '012'})
    s = cd_watch.snapshot(box)
    m = s['skills']['灭']
    assert m['ready'] is False
    assert m['cd_left'] == 12
    assert '12' in m['note']


# ══ 震爆：PBMBCD 法术层通道 + GCD 门 ═══════════════════════════════

def test_mb_ready_zero_ooc(patch):
    """法术层 000 + 脱战无目标（GCD 未知）→ 可放。"""
    box = patch(strings={'PBMBCD': '000'})
    s = cd_watch.snapshot(box)
    m = s['skills']['震爆']
    assert m['ready'] is True
    assert m['cd_left'] == 0


def test_mb_countdown_blocks_ready(patch):
    box = patch(strings={'PBMBCD': '007'})
    s = cd_watch.snapshot(box)
    m = s['skills']['震爆']
    assert m['ready'] is False
    assert m['cd_left'] == 7


def test_mb_gcd_still_gates_in_combat(patch):
    """法术层 000 但战斗中 GCD → 不可放。"""
    box = patch(_state(combat=True, has_target=True, frd='0'),
                strings={'PBMBCD': '000'})
    s = cd_watch.snapshot(box)
    m = s['skills']['震爆']
    assert m['ready'] is False
    assert m['cd_left'] == 0


def test_mb_secret_999_unknown(patch):
    box = patch(strings={'PBMBCD': '999'})
    s = cd_watch.snapshot(box)
    m = s['skills']['震爆']
    assert m['ready'] is None
    assert m['cd_left'] is None
    assert '机密' in m['note']


def test_mb_unexported_falls_back_to_gcd(patch):
    """PBMBCD 未导出 → 回退纯 GCD 语义（旧行为兼容）。"""
    box = patch(_state(combat=True, has_target=True, frd='0'))
    s = cd_watch.snapshot(box)
    m = s['skills']['震爆']
    assert m['ready'] is False
    assert '未导出' in m['note']


# ══ 星辰碎片：PBSTARCD 四态 + ID 观测 ══════════════════════════════

def test_star_ready_zero_with_id(patch):
    box = patch(strings={'PBSTARCD': '000'}, numbers={'PBSTARID': 19303.0})
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is True
    assert m['cd_left'] == 0
    assert '19303' in m['src']


def test_star_countdown(patch):
    box = patch(strings={'PBSTARCD': '021'}, numbers={'PBSTARID': 19303.0})
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is False
    assert m['cd_left'] == 21


def test_star_secret_999(patch):
    box = patch(strings={'PBSTARCD': '999'})
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is None
    assert '机密' in m['note']


def test_star_unresolved_dash(patch):
    """'-' = 未解析到技能（名字+动作条都找不到）——不是 API 缺失。"""
    box = patch(strings={'PBSTARCD': '-'})
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is None
    assert '未解析' in m['note']


def test_star_noapi(patch):
    box = patch(strings={'PBSTARCD': '--'})
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is None
    assert 'API' in m['note'] or '缺失' in m['note']


def test_star_unexported(patch):
    box = patch()
    s = cd_watch.snapshot(box)
    m = s['skills']['星辰碎片']
    assert m['ready'] is None
    assert '未导出' in m['note']


# ══ 瘟疫 / 拥抱：账即 CD 真值 ═════════════════════════════════════

def test_plague_embrace_from_ledger(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'),
                dotsecs='172321', nxt=8092.0)
    s = cd_watch.snapshot(box)
    assert s['skills']['瘟疫']['cd_left'] == 23
    assert s['skills']['瘟疫']['ready'] is False
    assert s['skills']['拥抱']['cd_left'] == 21
    assert s['skills']['拥抱']['ready'] is False


def test_plague_embrace_ready(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'),
                dotsecs='170000', nxt=2944.0)
    s = cd_watch.snapshot(box)
    assert s['skills']['瘟疫']['ready'] is True
    assert s['skills']['拥抱']['ready'] is True


# ══ GCD 判定（只认战斗中+有目标）══════════════════════════════════

def test_gcd_not_guessed_out_of_combat(patch):
    """★脱战 nxt=0 是「未决策」，报 GCD 忙是假阳性（曾发生过）。"""
    box = patch(_state(combat=False, has_target=False))
    s = cd_watch.snapshot(box)
    assert 'GCD 未知' in s['gcd']
    assert s['skills']['鞭子']['ready'] is True


def test_gcd_active_in_combat(patch):
    box = patch(_state(combat=True, has_target=True, frd='0'))
    s = cd_watch.snapshot(box)
    assert s['gcd'] == 'GCD 中'
    assert s['skills']['鞭子']['ready'] is False


# ══ 内存冷却帧覆盖（2026-12-05 战斗中真值通道）════════════════════

def test_cd_mem_override_combat_truth(patch, monkeypatch):
    """fresh cd_mem → 灭/震爆/星辰 用内存真值；过期帧=可放；缺席键回退不崩。"""
    box = patch(_state(combat=True, has_target=True, frd='0'))
    monkeypatch.setattr(cd_watch, 'read_cd_mem', lambda max_age=5.0: {
        'ts': time.time(), 'epoch': 1796405681.9, 'gt_now': 100.0,
        'spells': {
            '灭': {'dur': 10.02, 'start': 97.0, 'left': 7.0,
                   'ready': False, 'addr': 1},
            '震爆': {'dur': 8.17, 'start': 91.0, 'left': -0.8,
                     'ready': True, 'addr': 2},
        }, 'gcd': None, 'unknown': [], 'pairs': 3})
    s = cd_watch.snapshot(box)
    assert s['skills']['灭']['ready'] is False
    assert s['skills']['灭']['cd_left'] == 7.0
    assert '内存冷却帧' in s['skills']['灭']['src']
    assert s['skills']['震爆']['ready'] is True        # 过期帧 = 可放（战斗中！）
    # 星辰不在 cd_mem → 回退旧通道（unexported）不崩
    assert s['skills']['星辰碎片']['ready'] is None
    assert '未导出' in s['skills']['星辰碎片']['note']


def test_cd_mem_stale_falls_back(patch, monkeypatch):
    """cd_mem 缺席/过期 → None → 999 诚实降级路径不变。"""
    box = patch(_state(combat=True, has_target=True, frd='0'),
                strings={'PBMBCD': '999'})
    monkeypatch.setattr(cd_watch, 'read_cd_mem', lambda max_age=5.0: None)
    s = cd_watch.snapshot(box)
    assert s['skills']['震爆']['ready'] is None
    assert '机密' in s['skills']['震爆']['note']

# ══ 账编码异常：不崩，其余通道照常 ═════════════════════════════════

@pytest.mark.parametrize('bad', ['', '00', 'v12|20583.8', None, 'abcdef'])
def test_bad_ledger_does_not_break_snapshot(patch, bad):
    box = patch(_state(combat=True, has_target=True, frd='0'),
                dotsecs=bad, strings={'PBSWDCD': '005'})
    s = cd_watch.snapshot(box)
    # 账坏 → 瘟疫/拥抱 标不可判
    assert s['skills']['瘟疫']['ready'] is None
    assert s['skills']['拥抱']['ready'] is None
    # 但灭（PBSWDCD 通道）照常出值
    assert s['skills']['灭']['cd_left'] == 5
