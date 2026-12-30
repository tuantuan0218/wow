# -*- coding: utf-8 -*-
# cua_bridge 静态单测: 纯字符串断言(无源码 eval)。
# hello schema 的行为正确性由实弹链路背书: call('listWindows') 错一键即 NATIVE_PROTOCOL。
import importlib, json, sys

sys.path.insert(0, r'D:\tdsh\wow\tools')
cb = importlib.import_module('cua_bridge')


def test_config_has_nine_keys():
    """Runtime.swift:157 要求 config 恰好 9 键。"""
    need = {'maxRequestBytes', 'maxResponseBytes', 'axTimeoutMs',
            'textEventIntervalMs', 'maxClickHoldMs', 'screenshotTimeoutMs',
            'timeoutMs', 'graceMs', 'recentActivityWindowMs'}
    assert set(cb.CONFIG) == need


def test_remote_client_no_jsonrpc():
    """请求帧扁平: 不得混入 jsonrpc 键; 序列帧 id/method/params 三键。"""
    assert '"jsonrpc"' not in cb.REMOTE_CLIENT
    frag = '"id": m2 + "-" + str(i), "method": m2, "params": p2'
    assert frag in cb.REMOTE_CLIENT


def test_placeholder_failfast():
    """$APP_HANDLE 在 getApp 之前 → 远端快速失败, 不 TypeError。"""
    assert 'PLACEHOLDER_BEFORE_GETAPP' in cb.REMOTE_CLIENT


def test_call_auto_prepends_getapp():
    """params 含 $APP_HANDLE → 本地自动前置 getApp 步。"""
    import inspect
    src = inspect.getsource(cb.call)
    assert '$APP_HANDLE' in src and 'getApp' in src
    assert cb.WOW_APP.endswith('World of Warcraft.app')


def test_output_utf8_safe():
    """CLI 出口必须 reconfigure utf-8(否则 Windows cp936 打花中文名)。"""
    src = open(cb.__file__, encoding='utf-8').read()
    assert "sys.stdout.reconfigure(encoding='utf-8'" in src
