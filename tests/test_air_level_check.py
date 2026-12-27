# -*- coding: utf-8 -*-
"""air_level_check 静态/解析断言（零注入，只读通道）。"""
import re
from pathlib import Path
import sys
sys.path.insert(0, r'D:\tdsh\wow\tools')
import air_level_check as m


def test_no_injection_keywords():
    src = Path(m.__file__).read_text(encoding='utf-8')
    for kw in ('keybd_event', 'SendInput', 'CGenerate', 'PressKey', 'osascript -e', 'cliclick'):
        assert kw not in src, kw


def test_parse_chat():
    t = 'xx\n[AG] HUD 已刷新: lv12 xp34%\n[AG] HUD 已刷新: lv13 xp0%\n'
    assert m.parse_level_chat(t) == 13
    assert m.parse_level_chat('') is None
    assert m.parse_level_chat(None) is None


def test_parse_saved():
    assert m.parse_level_saved('AutoGrind60DB={\n["agrLevel"]=59,\n}') == 59
    assert m.parse_level_saved('nonsense') is None


def test_score_gate():
    assert m.main.__doc__ is None  # smoke
    assert m.RE_CHAT.search('lv60 xp1%')
