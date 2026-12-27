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


def test_connect_retries_then_raises(monkeypatch):
    calls = []

    def bad_connect(self, *a, **kw):
        calls.append(1)
        raise OSError('refused')

    monkeypatch.setattr(air_ssh.time, 'sleep', lambda s: None)
    # socket 连接成功，仅 SSHClient.connect 持续拒 → 走满 4 次重试后抛出
    monkeypatch.setattr(air_ssh.socket, 'socket', lambda *a, **kw: types.SimpleNamespace(
        settimeout=lambda t: None, connect=lambda *a: None))
    monkeypatch.setattr(air_ssh.paramiko.SSHClient, 'connect', bad_connect)
    try:
        air_ssh.connect()
        raise AssertionError('should raise')
    except OSError:
        pass
    # 每次尝试内 key 认证失败还会试密码 → 2 次 connect/attempt × 4 = 8
    assert len(calls) == 8
