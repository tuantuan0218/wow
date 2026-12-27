# -*- coding: utf-8 -*-
"""air_eyes.py 静态断言：只读取图+OCR 管道，零注入。"""
import io, os, re

P = os.path.join(os.path.dirname(__file__), '..', 'tools', 'air_eyes.py')


def _src():
    return io.open(P, encoding='utf-8').read()


def test_readonly_and_channels():
    s = _src()
    assert 'sftp.get' in s and '_ocr_screen.ps1' in s
    assert 'read_level' in s  # 复用 air_level_check 读链
    for kw in ('keybd_event', 'SendInput', 'cliclick', 'osascript', 'typeText'):
        assert kw not in s, kw


def test_lv_xp_regex():
    s = _src()
    assert r'[lL][vV](\d+)' in s and r'[xX][pP](\d+)' in s


def test_no_tmp_disk_writes():
    s = _src()
    assert '.longtask' in s  # 输出只落 .longtask（不写 C 盘之外系统目录）
    assert 'C:\\\\' not in s


def test_scene_classifier_present():
    s = _src()
    for kw in ("'LOADING'", "'CHAR_SELECT'", "'IN_WORLD?'", 'SCENE: '):
        assert kw in s, kw


def test_zone_names_as_world_signal():
    s = _src()
    assert '寒 脊 山 谷|丹 莫 罗' in s
