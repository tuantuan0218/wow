# -*- coding: utf-8 -*-
"""air_cua_check.sh 三关体检静态断言（只读，零注入）。"""
import io, os

P = os.path.join(os.path.dirname(__file__), '..', 'tools', 'air_cua_check.sh')


def _src():
    return io.open(P, encoding='utf-8').read()


def test_three_gates():
    s = _src()
    for g in ('G1 GUI_SESSION', 'G2 SCREENCAPTURE', 'G3 CUA_CAPTURE'):
        assert g in s, g
    assert 'AIR_CUA_CHECK:' in s


def test_zero_injection():
    s = _src()
    for kw in ('cliclick', 'osascript', 'key code', 'CGEvent', 'SendInput'):
        assert kw not in s, kw


def test_dsh_path_and_tmp_real_dir():
    s = _src()
    assert 'PATH="$HOME/.local/bin:$PATH"' in s
    assert '/private/tmp/' in s
    assert ' tmp2=/tmp/' not in s and ' tmp3=/tmp/' not in s
