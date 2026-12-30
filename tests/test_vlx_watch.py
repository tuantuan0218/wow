# -*- coding: utf-8 -*-
"""vlx_watch 单测: 判定与反应分流(不发真按键/真 ntfy, 全 monkeypatch)。"""
import importlib
import sys
import types

sys.path.insert(0, r'D:\tdsh\wow\tools')
vw = importlib.import_module('vlx_watch')


def _mkstate(hp, hpmax=100):
    return {'lv': 1, 'xp': 21, 'hp': hp, 'hpmax': hpmax,
            'mp': 50, 'mpmax': 100, 'stamp': '01:00:00'}


def test_stall_alert_fires_once(monkeypatch):
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'read_state', lambda: None)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    prev = {'last_seen_epoch': 0, 'alerted_stall': True}  # 已报过, 不应重复
    prev = vw.tick(dict(prev))
    assert fired == []
    prev = vw.tick({'last_seen_epoch': 0})  # 首拍即触发
    assert fired == ['VLX_STALL']
    assert prev['alerted_stall'] is True


def test_dead_triggers_enter_once(monkeypatch):
    pressed = []
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'read_state', lambda: _mkstate(0))
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'press_enter', lambda: pressed.append(1) or (0, 'ok'))
    prev = vw.tick({})
    assert pressed == [1] and fired == ['VLX_DEAD']
    prev = vw.tick(prev)  # 第二拍同一次死亡不再按
    assert pressed == [1]


def test_lowhp_alert_and_rearm(monkeypatch):
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'read_state', lambda: _mkstate(10))
    prev = vw.tick({})
    assert fired == ['VLX_LOWHP']
    prev = vw.tick(prev)  # 仍低血, 不重复报
    assert fired == ['VLX_LOWHP']
    monkeypatch.setattr(vw, 'read_state', lambda: _mkstate(80))
    vw.tick(prev)  # 回血解除武装
    monkeypatch.setattr(vw, 'read_state', lambda: _mkstate(5))
    vw.tick(prev)
    assert fired == ['VLX_LOWHP', 'VLX_LOWHP']


def test_healthy_quiet(monkeypatch):
    fired = []
    pressed = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'press_enter', lambda: pressed.append(1) or (0, 'ok'))
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'read_state', lambda: _mkstate(53, 53))
    vw.tick({})
    assert fired == [] and pressed == []


def test_classify_stage_maps_words(monkeypatch):
    """classify_stage: 命中阶段词才返回, 失败→unknown, 无词→other。"""
    import io, sys as _s
    fake = types.ModuleType('vision_ask')

    def mk(ans, rc=0):
        def ask(img, prompt):
            print(ans)
            return rc
        return ask

    fake.ask = mk('agegate')
    monkeypatch.setitem(_s.modules, 'vision_ask', fake)
    assert vw.classify_stage('x.png') == 'agegate'

    fake.ask = mk('答案: world', 0)
    assert vw.classify_stage('x.png') == 'world'

    fake.ask = mk('other', 0)
    assert vw.classify_stage('x.png') == 'other'

    fake.ask = mk('login', 1)          # 识图失败
    assert vw.classify_stage('x.png') == 'unknown'
