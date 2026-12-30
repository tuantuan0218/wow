# -*- coding: utf-8 -*-
# cua_bridge 静态单测: schema 完整性(9 config 键)+method 调用构造(不连网)
import importlib, json, sys

sys.path.insert(0, r'D:\tdsh\wow\tools')
cb = importlib.import_module('cua_bridge')


def test_config_has_nine_keys():
    """Runtime.swift:157 要求 config 恰好 9 键(除 inputGap/activityReadKey 可选)。"""
    need = {'maxRequestBytes', 'maxResponseBytes', 'axTimeoutMs',
            'textEventIntervalMs', 'maxClickHoldMs', 'screenshotTimeoutMs',
            'timeoutMs', 'graceMs', 'recentActivityWindowMs'}
    assert set(cb.CONFIG) == need


def test_remote_client_hello_schema():
    """hello 必须恰 4 键: type/protocol/runtimeKey/config。"""
    import re
    m = re.search(r'hello = (\{.*?\})\n', cb.REMOTE_CLIENT, re.S)
    assert m, 'REMOTE_CLIENT 内找不到 hello 构造'
    src = m.group(1)
    src = src.replace('RUNTIME', '"X"')          # RUNTIME 变量 → 字面量
    hello = eval(src, {'json': json})
    assert set(hello) == {'type', 'protocol', 'runtimeKey', 'config'}
    assert hello['type'] == 'hello' and hello['protocol'] == 1


def test_request_frame_flat_schema():
    """请求帧扁平: 只有 id/method/params, 不能带 jsonrpc 键。"""
    import re
    m = re.search(r'"id": method \+ "-1", "method": method, "params": params', cb.REMOTE_CLIENT)
    assert m, '请求帧必须是 {"id":..,"method":..,"params":..}'
    assert '"jsonrpc"' not in cb.REMOTE_CLIENT, '不得混入 jsonrpc 键'
