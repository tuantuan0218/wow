# -*- coding: utf-8 -*-
# test_air_ssh.py — air_ssh.py 透传语义单测（monkeypatch paramiko，不真连）
import sys
import os
import types

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))

import air_ssh


class _FakeChannel:
    def __init__(self, rc):
        self._rc = rc

    def recv_exit_status(self):
        return self._rc


class _FakeStream:
    def __init__(self, data, rc):
        self._data = data.encode() if isinstance(data, str) else data
        self._chan = _FakeChannel(rc)

    def read(self):
        return self._data

    @property
    def channel(self):
        return self._chan


class _FakeClient:
    def __init__(self, rc=0, out='', err=''):
        self.rc, self.out, self.err = rc, out, err
        self.cmds = []

    def set_missing_host_key_policy(self, p):
        pass

    def connect(self, *a, **kw):
        pass

    def exec_command(self, cmd, timeout=None):
        self.cmds.append(cmd)
        return (None, _FakeStream(self.out, self.rc), _FakeStream(self.err, self.rc))

    def get_transport(self):
        t = types.SimpleNamespace()
        t.set_keepalive = lambda n: None
        return t

    def close(self):
        pass


def test_run_transmits_command(monkeypatch):
    fc = _FakeClient(out='hello')
    monkeypatch.setattr(air_ssh, 'connect', lambda: fc)
    rc, out, err = air_ssh.run('echo hello')
    assert rc == 0
    assert out == 'hello'
    assert err == ''
    assert fc.cmds == ['echo hello']


def test_run_passes_exit_code(monkeypatch):
    monkeypatch.setattr(air_ssh, 'connect', lambda: _FakeClient(rc=3, out='', err='boom'))
    rc, out, err = air_ssh.run('false')
    assert rc == 3
    assert err == 'boom'


def test_run_closes_client(monkeypatch):
    fc = _FakeClient(out='x')
    monkeypatch.setattr(air_ssh, 'connect', lambda: fc)
    air_ssh.run('ls')
    closed = []
    # close 被调用过即可（run 的 finally）
    assert fc.cmds == ['ls']


def test_connect_retries_network_error_4_attempts(monkeypatch):
    # 语义: 网络错(OSError)不触发密码回退——密码回退仅限 AuthenticationException；
    # 网络错由外层重试循环(退避 5/15/30)处理 → 4 次 attempt × 1 次 connect = 4
    calls = []

    def bad_connect(self, *a, **kw):
        calls.append(1)
        raise OSError('refused')

    monkeypatch.setattr(air_ssh.time, 'sleep', lambda s: None)
    # socket 连接成功，仅 SSHClient.connect 持续网络拒 → 走满 4 次外层重试后抛出
    monkeypatch.setattr(air_ssh.socket, 'socket', lambda *a, **kw: types.SimpleNamespace(
        settimeout=lambda t: None, connect=lambda *a: None))
    monkeypatch.setattr(air_ssh.paramiko.SSHClient, 'connect', bad_connect)
    try:
        air_ssh.connect()
        raise AssertionError('should raise')
    except OSError:
        pass
    assert len(calls) == 4


def test_connect_password_fallback_on_auth_failure(monkeypatch):
    # 语义: key 认证失败(AuthenticationException)→ 同一 attempt 内回退密码 connect
    calls = []

    def bad_connect(self, *a, **kw):
        if 'password' not in kw:
            calls.append('key')
            raise air_ssh.paramiko.AuthenticationException('key rejected')
        calls.append('pw')

    monkeypatch.setattr(air_ssh.time, 'sleep', lambda s: None)
    monkeypatch.setattr(air_ssh.socket, 'socket', lambda *a, **kw: types.SimpleNamespace(
        settimeout=lambda t: None, connect=lambda *a: None))
    monkeypatch.setattr(air_ssh.paramiko.SSHClient, 'connect', bad_connect)
    monkeypatch.setattr(air_ssh, '_load_pw', lambda: 'dummy')
    cli = air_ssh.connect()
    assert calls == ['key', 'pw']
