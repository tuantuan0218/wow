# -*- coding: utf-8 -*-
"""air_level_check 静态/解析/退出码断言（零注入，只读通道，ssh 全打桩）。"""
from pathlib import Path
import sys
sys.path.insert(0, r'D:\tdsh\wow\tools')
import air_level_check as m


def test_no_injection_keywords():
    src = Path(m.__file__).read_text(encoding='utf-8')
    for kw in ('keybd_event', 'SendInput', 'CGenerate', 'PressKey', 'osascript -e', 'cliclick',
               'CGEvent', 'keypress', 'PostMessage', 'SendKeys', 'xdotool'):
        assert kw not in src, kw


def test_no_ssh_write(monkeypatch):
    """远端命令只允许只读 tail/cat，绝不发键/写文件。"""
    cmds = []

    def fake_run(cmd):
        cmds.append(cmd)
        return 0, '', ''

    monkeypatch.setattr(m, 'run', fake_run)
    lv, src_, note = m.read_level()
    assert lv is None and src_ == 'none'
    assert cmds, 'should have attempted read'
    for c in cmds:
        low = c.lower()
        assert low.startswith('tail ') or low.startswith('cat '), c
        for bad in ('rm ', 'mv ', 'touch ', 'osascript', 'cliclick', 'kill', 'keypress', 'cgevent'):
            assert bad not in low, (c, bad)
        assert low.count('>') == low.count('>/dev/null'), c  # 只允许 2>/dev/null 重定向


def test_exit_1_below_60(monkeypatch, capsys):
    saved = 'AutoGrind60DB={\n["agrLevel"]=45,\n["agrXp"]=12,\n}'
    monkeypatch.setattr(m, '_remote_read', lambda path, tail=200000: saved)
    assert m.main() == 1
    out = capsys.readouterr().out
    assert 'SCORE: 45' in out


def test_exit_0_at_60(monkeypatch, capsys):
    saved = 'AutoGrind60DB={\n["agrLevel"]=60,\n["agrXp"]=0,\n}'
    monkeypatch.setattr(m, '_remote_read', lambda path, tail=200000: saved)
    assert m.main() == 0
    out = capsys.readouterr().out
    assert 'SCORE: 60' in out


def test_exit_2_no_data(monkeypatch, capsys):
    monkeypatch.setattr(m, '_remote_read', lambda path, tail=200000: '')
    assert m.main() == 2
    out = capsys.readouterr().out
    assert 'SCORE: N/A' in out
    assert 'SCORE: 0' not in out
    assert 'READ_FAIL' in out
