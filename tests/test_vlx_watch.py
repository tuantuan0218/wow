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


def test_stage_tick_edge_trigger(monkeypatch):
    """阶段沿触发: 变才播报; unknown 不覆盖已知阶段; 节流窗口内不再抓屏。"""
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'grab_frame', lambda p: True)
    monkeypatch.setattr(vw, 'frontmost_bundle', lambda: 'com.blizzard.worldofwarcraft')
    seq = iter(['agegate', 'agegate', 'unknown', 'world'])
    monkeypatch.setattr(vw, 'classify_stage', lambda p: next(seq))
    prev = {'last_stage_at': 0}
    for _ in range(4):
        prev['last_stage_at'] = 0      # 绕过 30s 节流
        prev = vw.stage_tick(prev, 'f.png')
    assert fired == ['VLX_STAGE', 'VLX_STAGE']   # agegate→world 两次
    assert prev['stage'] == 'world'


def test_stage_tick_throttled(monkeypatch):
    """节流: 窗口内不抓屏不播报。"""
    calls = []
    monkeypatch.setattr(vw, 'grab_frame', lambda p: calls.append(1) or True)
    monkeypatch.setattr(vw, 'classify_stage', lambda p: 'world')
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    import time as _t
    prev = {'last_stage_at': _t.time()}
    vw.stage_tick(prev, 'f.png')
    assert calls == []


def test_ntfy_falls_back_to_gh(monkeypatch):
    """ntfy 失败(429 额度满)→gh_alert 兜底。"""
    fired = []
    monkeypatch.setattr(vw, 'gh_alert', lambda t, m: fired.append((t, m)) or True)

    class FakeErr(Exception):
        pass
    import urllib.error as ue
    def boom(req, timeout):
        raise ue.HTTPError('url', 429, 'limit reached', {}, None)
    import urllib.request as ur
    monkeypatch.setattr(ur, 'urlopen', boom)
    ok = vw.ntfy('VLX_STALL', 'test')
    assert ok is True and fired and fired[0][0] == 'VLX_STALL'


def test_gh_alert_throttle(monkeypatch):
    """gh 通道 30min 节流: 首次发, 窗口内拒发。"""
    monkeypatch.setattr(vw, 'GH_ALERT_MIN_GAP', 1800)
    calls = []
    class R:
        returncode = 0
    monkeypatch.setattr(vw.subprocess, 'run',
                        lambda *a, **k: calls.append(1) or R())
    vw._gh_last['t'] = 0.0
    assert vw.gh_alert('T', 'm1') is True
    assert vw.gh_alert('T', 'm2') is False   # 节流窗内
    assert calls == [1]


def test_read_state_parses_and_computes_age(monkeypatch):
    """iter29: 行首时间戳 + 艾尔 date 行 → 真实 age_sec(跨午夜也要对)。"""
    fake = ('[E][Lua] 10:20:00 AGSTATE lv5 xp21% hp30/53 mp40/60\n'
            '2026-12-30 10:21:30\n')
    monkeypatch.setattr(vw, 'run', lambda cmd: (0, fake, ''))
    st = vw.read_state()
    assert st['lv'] == 5 and st['hp'] == 30 and st['hpmax'] == 53
    assert st['age_sec'] == 90.0


def test_read_state_none_when_no_agstate(monkeypatch):
    """General.log 空(客户端卡适龄页) → None, 上游按停滞处理。"""
    monkeypatch.setattr(vw, 'run', lambda cmd: (0, '2026-12-30 10:21:30\n', ''))
    assert vw.read_state() is None


def test_read_state_midnight_wrap(monkeypatch):
    """23:59:50 的心跳, 艾尔当前 00:00:20 → age=30s(不是负数)。"""
    fake = '23:59:50 AGSTATE lv5 xp21% hp30/53 mp40/60\n2026-12-31 00:00:20\n'
    monkeypatch.setattr(vw, 'run', lambda cmd: (0, fake, ''))
    assert vw.read_state()['age_sec'] == 30.0


def test_stale_heartbeat_blocked(monkeypatch):
    """iter30: 读到心跳但 age>STALL_SEC → 僵尸心跳, 播报一次且不触发低血/死亡反应。"""
    fired = []
    pressed = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'press_enter', lambda: pressed.append(1) or (0, 'ok'))
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'read_state',
                        lambda: dict(_mkstate(0), age_sec=999))   # 死亡但心跳999s老
    prev = vw.tick({})
    assert fired == ['VLX_STALE_HEARTBEAT'] and pressed == []
    prev = vw.tick(prev)   # 沿触发: 不重复
    assert fired == ['VLX_STALE_HEARTBEAT'] and pressed == []


def test_fresh_heartbeat_normal_react(monkeypatch):
    """iter30 对照: age 新鲜时正常走死亡反应。"""
    fired = []
    pressed = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'press_enter', lambda: pressed.append(1) or (0, 'ok'))
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'read_state',
                        lambda: dict(_mkstate(0), age_sec=5))
    vw.tick({})
    assert pressed == [1] and 'VLX_DEAD' in fired


def test_frontmost_short_circuits_to_other(monkeypatch):
    """iter34: frontmost 非 WoW → 不花识图直接判 other 并落盘。"""
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'grab_frame', lambda p: (_ for _ in ()).throw(
        AssertionError('被遮挡时不应抓屏')))
    monkeypatch.setattr(vw, 'frontmost_bundle', lambda: 'com.deepseek.dsh')
    prev = {'last_stage_at': 0}
    prev = vw.stage_tick(prev, 'f.png')
    assert prev.get('stage') is None          # other 不覆盖已知阶段
    txt = open(vw.WORK + '/vlx_stage.txt', encoding='utf-8').read()
    assert 'frontmost=com.deepseek.dsh' in txt


def test_frontmost_wow_falls_through(monkeypatch):
    """iter34 对照: frontmost=WoW → 走正常识图分类。"""
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'grab_frame', lambda p: True)
    monkeypatch.setattr(vw, 'frontmost_bundle', lambda: 'com.blizzard.worldofwarcraft')
    seq = iter(['agegate'])
    monkeypatch.setattr(vw, 'classify_stage', lambda p: next(seq))
    prev = {'last_stage_at': 0}
    prev = vw.stage_tick(prev, 'f.png')
    assert prev.get('stage') == 'agegate'


def test_gh_alert_same_title_gap(monkeypatch):
    """同类告警 2h 不重复: 越过 30min 节流但仍拦。"""
    import time as _t
    calls = []
    class R:
        returncode = 0
    monkeypatch.setattr(vw.subprocess, 'run', lambda *a, **k: calls.append(1) or R())
    monkeypatch.setattr(vw, 'GH_ALERT_MIN_GAP', 1800)
    monkeypatch.setattr(vw, 'GH_ALERT_SAME_GAP', 7200)
    vw._gh_last['t'] = 0.0
    vw._gh_last_key['k'] = None
    assert vw.gh_alert('STALL', 'm1') is True
    vw._gh_last['t'] = _t.time() - 3600      # 1h 后, 过了 30min 但没到 2h
    assert vw.gh_alert('STALL', 'm2') is False
    vw._gh_last['t'] = _t.time() - 7300      # 2h+ 后
    assert vw.gh_alert('STALL', 'm3') is True
    vw._gh_last['t'] = _t.time() - 3600
    assert vw.gh_alert('OTHER', 'm4') is True   # 不同类不受同窗限制


def test_check_credentials_alert_once(monkeypatch):
    """凭据到位→播报一次; 已提醒过→不再播。"""
    import glob as _g
    monkeypatch.setattr(vw, 'CRED_GLOB', r'D:\tdsh\nonexist\bnet_*.txt')
    vw._cred_alerted['v'] = False
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    assert vw.check_credentials() is False
    # 模拟凭据出现
    monkeypatch.setattr(vw.glob, 'glob', lambda p: ['D:/fake/bnet_zzc.txt'])
    assert vw.check_credentials() is True
    assert fired == ['BNET_CRED']
    assert vw.check_credentials() is True
    assert fired == ['BNET_CRED']   # 不重复


def test_stall_recovery_alert(monkeypatch):
    """停滞(报过 VLX_STALL)→AGSTATE 恢复 → VLX_ALIVE 沿播报一次。"""
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'press_enter', lambda: (0, 'ok'))
    st = _mkstate(30)
    st['age_sec'] = 5
    monkeypatch.setattr(vw, 'read_state', lambda: st)
    prev = {'alerted_stall': True}          # 停滞中
    vw.tick(prev)
    assert 'VLX_ALIVE' in fired
    assert prev.get('alerted_stall') is False
    n = fired.count('VLX_ALIVE')
    vw.tick(prev)                            # 第二拍不再报(沿已过)
    assert fired.count('VLX_ALIVE') == n




def test_disconnect_latch_two_frames(monkeypatch):
    """断线反应迟滞: 首帧只记录, 连续 2 帧命中才 click。"""
    clicked = []
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, '_disc_state', {'last_hit': False})
    import types
    box = {'xmin': 100, 'ymin': 100, 'xmax': 200, 'ymax': 150}
    def fake_detect(img, q):
        if q == 'login button':
            return {'bbox_list': []}          # 无登录按钮(真 world 场景)
        return {'bbox_list': [dict(box)]}
    fake = types.SimpleNamespace(detect_any=fake_detect)
    monkeypatch.setitem(__import__('sys').modules, '_vlx_seeker', fake)
    # 首帧: do_click=True 但迟滞拦
    r1 = vw.check_disconnect('f.png')
    assert r1['acted'] is False and r1['note'] == 'first-hit-await-confirm'
    # 连续帧: 走 click 分支(cua call 会异常→acted None, 但迟滞已放行)
    r2 = vw.check_disconnect('f.png')
    assert r2['found'] is True and r2.get('ntfy') in (True, False)
    assert vw._disc_state['last_hit'] is False
    # do_click=False: 保守模式不点
    vw._disc_state['last_hit'] = False
    r3 = vw.check_disconnect('f.png', do_click=False)
    assert r3['note'] == 'click-disabled'


def test_disconnect_miss_resets_latch(monkeypatch):
    """miss 后迟滞复位。"""
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    import types
    fake = types.SimpleNamespace(detect_any=lambda img, q: {'bbox_list': []})
    monkeypatch.setitem(__import__('sys').modules, '_vlx_seeker', fake)
    vw._disc_state['last_hit'] = True
    r = vw.check_disconnect('f.png')
    assert r == {'found': False} and vw._disc_state['last_hit'] is False


def test_stale_login_alert(monkeypatch):
    """login 停留>2h→VLX_STALE_LOGIN 一次; world 后复位。"""
    import time as _t
    fired = []
    monkeypatch.setattr(vw, 'ntfy', lambda t, m: fired.append(t) or True)
    monkeypatch.setattr(vw, 'log', lambda rec: None)
    monkeypatch.setattr(vw, 'STALE_LOGIN_SEC', 0.05)
    vw._login_since.update(t=None, alerted=False)
    vw.check_stale_login('login')            # 起点
    _t.sleep(0.06)
    vw.check_stale_login('login')            # 超时→报
    assert fired == ['VLX_STALE_LOGIN']
    vw.check_stale_login('login')            # 已报过不重复
    assert fired == ['VLX_STALE_LOGIN']
    vw.check_stale_login('world')            # 复位
    assert vw._login_since['t'] is None and vw._login_since['alerted'] is False
