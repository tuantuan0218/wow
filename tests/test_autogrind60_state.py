# -*- coding: utf-8 -*-
# test_autogrind60_state.py — AutoGrind60 AGRSTATE 导出静态断言（loop iter4）
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, 'game_addons', 'AutoGrind60', 'AutoGrind60.lua')
TOC = os.path.join(ROOT, 'game_addons', 'AutoGrind60', 'AutoGrind60.toc')


def _read(p):
    with open(p, 'r', encoding='utf-8') as f:
        return f.read()


def _refreshhud_body(src):
    """截取 refreshHUD 函数体：从定义行到下一个顶层 function 定义或文件尾。"""
    start = src.index('local function refreshHUD')
    m = re.search(r'\n(?:local function |function [A-Za-z_])', src[start + 10:])
    end = start + 10 + m.start() if m else len(src)
    return src[start:end]


def test_agrstate_in_refreshhud_body():
    body = _refreshhud_body(_read(LUA))
    assert '_G.AGRSTATE' in body, 'AGRSTATE 必须挂在 refreshHUD 函数体内'


def test_agrstate_format_lv_xp():
    body = _refreshhud_body(_read(LUA))
    assert re.search(r'lv%d', body), 'AGRSTATE 格式须含 lv%d'
    assert re.search(r'xp%d%%', body), 'AGRSTATE 格式须含 xp%d%%'


def test_agrver_line_v16():
    src = _read(LUA)
    m = re.search(r'_G\.AGRVER\s*=\s*"AutoGrind60-v1\.8"', src)
    assert m, '_G.AGRVER 必须为 AutoGrind60-v1.6'


def test_header_v16():
    src = _read(LUA)
    header = src.splitlines()[0]
    assert 'v1.8' in header, '文件头第 1 行须含 v1.6'


def test_toc_version_16():
    toc = _read(TOC)
    assert '## Version: 1.8' in toc, 'toc 版本须为 1.7'


def test_savedvars_export_v17():
    """v1.7：SavedVariables 持久导出（agrLevel/agrXp/agrVer/agrTs）。"""
    import io, os
    src = io.open(os.path.join(os.path.dirname(__file__), '..', 'game_addons', 'AutoGrind60', 'AutoGrind60.lua'), encoding='utf-8').read()
    # v1.9c 起插件走 local DB = AutoGrind60DB 别名写字段 → 断言别名绑定 + 字段齐
    assert 'local DB = AutoGrind60DB' in src, 'DB 别名绑定丢失'
    for kw in ['DB.agrLevel', 'DB.agrXp', 'DB.agrVer', 'DB.agrTs', 'pcall(time)']:
        assert kw in src, kw
    assert 'AutoGrind60DB = AutoGrind60DB or {}' in src
    toc = io.open(os.path.join(os.path.dirname(__file__), '..', 'game_addons', 'AutoGrind60', 'AutoGrind60.toc'), encoding='utf-8').read()
    assert '## SavedVariables: AutoGrind60DB' in toc
    db_at = src.index('DB.agrLevel')   # v1.9c: 走 local DB 别名写字段
    assert src.index('_G.AGRSTATE') < db_at, '导出须紧跟 AGRSTATE 之后（同一拍刷新）'


def test_chatlog_channel_v18():
    """v1.8：LoggingChat 自启（pcall SetCVar，零按键）+ 每10拍打印 AGRSTATE 行。"""
    import io, os
    src = io.open(os.path.join(os.path.dirname(__file__), '..', 'game_addons', 'AutoGrind60', 'AutoGrind60.lua'), encoding='utf-8').read()
    assert 'pcall(SetCVar, "LoggingChat", "1")' in src
    assert 'pcall(print, "[AG] HUD 已刷新: " .. tostring(_G.AGRSTATE))' in src
    assert 'hudBeat % 10 == 0' in src
    for kw in ('keybd_event', 'SendInput', 'cliclick', 'osascript'):
        assert kw not in src, kw
    assert src.index('LoggingChat') > 450  # 载入段，事件注册之前/独立，不进 CLEU 关键路径
