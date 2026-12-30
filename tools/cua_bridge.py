# -*- coding: utf-8 -*-
"""cua_bridge.py — 走 DSH CUA helper 的只读眼（艾尔 Mac），零注入。

为什么: 辅助访问被拒(-1719)的 sshd-keygen-wrapper 用不了 System Events;
但 DSH 自带的 dsh-cua-native 持有 kTCCServiceAccessibility=2, 它在
/tmp/dsh-cua-501/<runtimeKey>.sock 上开 JSONL 服务。本工具就是它的最小客户端。

协议(实测, 源码 CuaNative/Runtime.swift:155 + Protocol.swift:71):
  1) 连接 unix socket
  2) 发一行 hello JSON: {"type":"hello","protocol":1,"runtimeKey":<key>,"config":{9 键}}
     9 键 = maxRequestBytes/maxResponseBytes/axTimeoutMs/textEventIntervalMs/
            maxClickHoldMs/screenshotTimeoutMs/timeoutMs/graceMs/recentActivityWindowMs
     少一个 → NATIVE_PROTOCOL "Expected shared helper protocol 1 hello for this runtime"
  3) 收一行 ready {"type":"ready","instanceId":...,"pid":...}
  4) 发请求行: {"id":"<str>","method":"<name>","params":{}}  (扁平, 不能带 jsonrpc 键!)
  5) 收结果行: {"id":...,"result":...}

已知 method: listApps → [{bundleId,identity,isRunning,name,pid}]

用法:
  python tools/cua_bridge.py listApps
  python tools/cua_bridge.py raw <method>          # 任意 method 试水(只读优先)
输出: JSON 到 stdout; exit 0 成功, 2 连接/握手失败。
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')

READY_DIR = '/tmp/dsh-cua-501'
CONFIG = {
    'maxRequestBytes': 1048576, 'maxResponseBytes': 16777216,
    'axTimeoutMs': 8000, 'textEventIntervalMs': 30, 'maxClickHoldMs': 120,
    'screenshotTimeoutMs': 15000, 'timeoutMs': 30000, 'graceMs': 2000,
    'recentActivityWindowMs': 'off',
}


def _ssh(cmd: str, timeout: int = 60):
    from air_ssh import run
    return run(cmd)


def discover() -> str | None:
    """返回 runtimeKey(ready 文件里的), 发现失败→None。"""
    rc, out, err = _ssh("ls %s/*.ready 2>/dev/null | head -1" % READY_DIR)
    if rc != 0 or not (out or '').strip():
        return None
    path = out.strip().splitlines()[0].strip()
    rc, out, err = _ssh("cat '%s' 2>/dev/null" % path)
    if rc != 0:
        return None
    try:
        return json.loads(out.strip()).get('runtimeKey')
    except Exception:
        return None


REMOTE_CLIENT = r"""
import socket, json, sys, time
RUNTIME = sys.argv[1]
method = sys.argv[2]
params = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(30)
s.connect("/tmp/dsh-cua-501/%s.sock" % RUNTIME)
hello = {"type": "hello", "protocol": 1, "runtimeKey": RUNTIME, "config": {
  "maxRequestBytes": 1048576, "maxResponseBytes": 16777216, "axTimeoutMs": 8000,
  "textEventIntervalMs": 30, "maxClickHoldMs": 120, "screenshotTimeoutMs": 15000,
  "timeoutMs": 30000, "graceMs": 2000, "recentActivityWindowMs": "off"}}
s.sendall(json.dumps(hello).encode() + b"\n")
buf = b""
while b"\n" not in buf:
    buf += s.recv(65536)
line, buf = buf.split(b"\n", 1)
if b'"ready"' not in line:
    print("HANDSHAKE_REJECTED " + line.decode("utf-8", "replace")[:200]); sys.exit(2)
s.sendall(json.dumps({"id": method + "-1", "method": method, "params": params}).encode() + b"\n")
buf2 = buf
deadline = time.time() + 25
while b"\n" not in buf2 and time.time() < deadline:
    try:
        chunk = s.recv(262144)
    except socket.timeout:
        break
    if not chunk:
        break
    buf2 += chunk
sys.stdout.buffer.write(__import__("base64").b64encode(buf2[:8000]))
"""


def _remote_call(runtime_key: str, method: str, params: dict, timeout: int = 90) -> str:
    """把最小客户端经 ssh 送到艾尔执行, 返回原始 JSON 行。"""
    import base64
    payload = base64.b64encode(REMOTE_CLIENT.encode()).decode()
    args = "'%s' '%s' '%s'" % (runtime_key, method, json.dumps(params))
    cmd = ("echo %s | base64 -d | python3 - %s" % (payload, args))
    rc, out, err = _ssh(cmd, timeout=timeout)
    if rc != 0 and not (out or '').strip():
        raise RuntimeError('remote client rc=%s err=%s' % (rc, (err or '')[:200]))
    # 远端回 base64(保 UTF-8 字节), 本地解码——绕开 Windows GBK 解码乱码
    import base64 as _b64
    txt = (out or '').strip()
    try:
        return _b64.b64decode(txt.splitlines()[-1]).decode('utf-8', 'replace').strip()
    except Exception:
        return txt


def call(method: str, params: dict | None = None, timeout: int = 90):
    key = discover()
    if not key:
        raise RuntimeError('cua_bridge: 未发现 ready 记录(runtimeKey)')
    raw = _remote_call(key, method, params or {}, timeout=timeout)
    if raw.startswith('HANDSHAKE_REJECTED'):
        raise RuntimeError(raw[:200])
    try:
        return json.loads(raw.splitlines()[-1])
    except Exception:
        return {'raw': raw[:2000]}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 1
    method = argv[1]
    params = json.loads(argv[2]) if len(argv) > 2 else {}
    try:
        res = call(method, params)
    except Exception as e:
        print('CONNECT_FAIL: %s' % e, file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(json.dumps(res, ensure_ascii=False)[:8000])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
