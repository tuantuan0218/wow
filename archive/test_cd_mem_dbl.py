# -*- coding: utf-8 -*-
"""cd_mem_dbl.spell_for 单测：内置预设 + 学习表（cd_mem_map.json）覆盖。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cd_mem_dbl  # noqa: E402


def test_load_map_mtime_reread(monkeypatch, tmp_path):
    """learn 热生效路径：mtime 变化 → 重读到新值；不存在 → 空表不抛错。"""
    mp = tmp_path / 'map.json'
    mp.write_text(json.dumps({'星辰碎片': 15.31}, ensure_ascii=False),
                  encoding='utf-8')
    monkeypatch.setattr(cd_mem_dbl, 'MAP_FILE', str(mp))
    cd_mem_dbl._map_cache['mtime'] = None
    assert cd_mem_dbl.load_map() == [(15.31, '星辰碎片')]
    import os
    import time as _t
    _t.sleep(0.02)                                   # 确保 mtime 变化
    mp.write_text(json.dumps({'星辰碎片': 15.55, '灭': 10.35},
                             ensure_ascii=False), encoding='utf-8')
    got = cd_mem_dbl.load_map()
    assert (15.55, '星辰碎片') in got and (10.35, '灭') in got
    monkeypatch.setattr(cd_mem_dbl, 'MAP_FILE', str(tmp_path / 'nope.json'))
    cd_mem_dbl._map_cache['mtime'] = None
    assert cd_mem_dbl.load_map() == []


def test_spell_for_builtin():
    """内置预设：瘟疫24.071/震爆8.17/GCD1.5 命中；未录入返回 None。"""
    assert cd_mem_dbl.spell_for(24.071) == '瘟疫'
    assert cd_mem_dbl.spell_for(8.172) == '震爆'
    assert cd_mem_dbl.spell_for(1.5) == 'GCD'
    assert cd_mem_dbl.spell_for(15.31) is None      # 星辰未录入 → 学习候选


def test_spell_for_override_wins(monkeypatch, tmp_path):
    """学习表优先且可覆盖内置窗口；未覆盖项走内置。"""
    mp = tmp_path / 'map.json'
    mp.write_text(json.dumps({'星辰碎片': 15.31, '灭': 10.35}, ensure_ascii=False),
                  encoding='utf-8')
    monkeypatch.setattr(cd_mem_dbl, 'MAP_FILE', str(mp))
    cd_mem_dbl._map_cache['mtime'] = None           # 强制重读
    assert cd_mem_dbl.spell_for(15.31) == '星辰碎片'
    assert cd_mem_dbl.spell_for(10.35) == '灭'       # 覆盖内置 (10.0, '灭')
    assert cd_mem_dbl.spell_for(24.071) == '瘟疫'    # 未覆盖 → 内置


def test_embrace_not_stolen_by_star(monkeypatch, tmp_path):
    """★回归（真实事故）：学习表星辰碎片=30.0 不得吃掉拥抱的 ds 帧。

    05:02 录入星辰 30.0 后，拥抱（ds 格式 30.0~30.1）被判成星辰再被
    调用端 continue 丢弃 → 拥抱真值整批消失（watchB-H 拥抱计数全 0）。
    """
    mp = tmp_path / 'map.json'
    mp.write_text(json.dumps({'星辰碎片': 30.0}, ensure_ascii=False),
                  encoding='utf-8')
    monkeypatch.setattr(cd_mem_dbl, 'MAP_FILE', str(mp))
    cd_mem_dbl._map_cache['mtime'] = None
    # ds = PBRotate 内部账对 → 必是拥抱
    assert cd_mem_dbl.spell_for(30.0, 'ds') == '拥抱'
    assert cd_mem_dbl.spell_for(30.1, 'ds') == '拥抱'
    # se = UI 按钮冷却帧 → 星辰
    assert cd_mem_dbl.spell_for(30.012, 'se') == '星辰碎片'
    assert cd_mem_dbl.spell_for(30.0, 'se') == '星辰碎片'
    # 无 fmt（旧调用）仍按学习表（向后兼容）
    assert cd_mem_dbl.spell_for(30.0) == '星辰碎片'
