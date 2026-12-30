# -*- coding: utf-8 -*-
# test_autogrind60_static.py — AutoGrind60 静态断言：AGRSTATE 挂载（阶段2③）
import re

LUA = 'game_addons/AutoGrind60/AutoGrind60.lua'


def read_lua():
    with open(LUA, 'r', encoding='utf-8') as f:
        return f.read()


def test_agrstate_exported_in_refreshhud():
    """AGRSTATE 必须在 refreshHUD 内导出, 且字段 lv/xp/hp/mp 齐(v1.9f 起含 hp/mp)。"""
    src = read_lua()
    assert '_G.AGRSTATE = string.format(' in src
    assert 'lv%d xp%d%%' in src
    assert 'hp%d/%d' in src and 'mp%d/%d' in src


def test_agrstate_fallback_never_nil():
    """兜底串必须以 lv0 xp0% 开头(永不为 nil), 允许其后带 hp?/? mp?/?。"""
    src = read_lua()
    assert '_G.AGRSTATE = "lv0 xp0%' in src


def test_agrstate_inside_refreshhud():
    src = read_lua()
    fn_at = src.index('local function refreshHUD')
    mount_at = src.index('_G.AGRSTATE')
    assert fn_at < mount_at, 'AGRSTATE 必须挂在 refreshHUD 既有渲染 fn 内'


def test_agrstate_uses_pcall_guards():
    src = read_lua()
    m = re.search(r'local okS, lvNum = pcall\((.+?)\)', src)
    assert m, 'lv 读取必须 pcall 包裹'
    assert 'okL and lv' in src or 'lv' in m.group(1)


def test_version_bumped():
    src = read_lua()
    assert 'AutoGrind60-v1.8' in src
    with open('game_addons/AutoGrind60/AutoGrind60.toc', 'r', encoding='utf-8') as f:
        toc = f.read()
    assert '## Version: 1.8' in toc
