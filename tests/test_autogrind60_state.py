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
    m = re.search(r'_G\.AGRVER\s*=\s*"AutoGrind60-v1\.6"', src)
    assert m, '_G.AGRVER 必须为 AutoGrind60-v1.6'


def test_header_v16():
    src = _read(LUA)
    header = src.splitlines()[0]
    assert 'v1.6' in header, '文件头第 1 行须含 v1.6'


def test_toc_version_16():
    toc = _read(TOC)
    assert '## Version: 1.6' in toc, 'toc 版本须为 1.6'
