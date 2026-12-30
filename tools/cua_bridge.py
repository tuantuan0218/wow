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

import base64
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
handle = None                          # getApp 后由响应回填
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
# 多请求序列: AXWorker.targets 是每连接的(appHandle 跨连接即 STALE_APP),
# 所以一条连接内: 先 getApp 拿 handle, 再把后续 method 逐个发完, 输出多行 JSONL。
out_lines = [line]                     # 第 1 行 = ready 握手回执
reqs = json.loads(sys.argv[4])         # [{"method":..,"params":{..}}, ...]
for i, rq in enumerate(reqs):
    m2 = rq.get("method", "")
    p2 = rq.get("params") or {}
    if isinstance(p2, dict) and "$APP_HANDLE" in json.dumps(p2):
        if handle is None:
            out_lines.append(json.dumps({"error": "PLACEHOLDER_BEFORE_GETAPP: $APP_HANDLE 需要先跑 getApp 步"}).encode())
            break
        p2 = json.loads(json.dumps(p2).replace("$APP_HANDLE", handle))
    s.sendall(json.dumps({"id": m2 + "-" + str(i), "method": m2, "params": p2}).encode() + b"\n")
    fr = buf
    deadline = time.time() + 60
    line2 = b""
    for _ in range(40):                      # diagnostic 帧最多跳 40 次
        while b"\n" not in fr and time.time() < deadline:
            try:
                chunk = s.recv(262144)
            except socket.timeout:
                break
            if not chunk:
                break
            fr += chunk
        if b"\n" not in fr:
            break
        line2, fr = fr.split(b"\n", 1)
        buf = fr
        try:
            probe = json.loads(line2)
        except Exception:
            probe = {}
        if probe.get("type") == "diagnostic":
            continue                          # 非结果帧, 继续读
        break
    if line2:
        # screenshot 的 image 是多 MB base64 PNG: 写 Mac 侧 /tmp/cua_shot.png, 回传只带路径+尺寸
        try:
            probe2 = json.loads(line2)
        except Exception:
            probe2 = {}
        img = None
        if isinstance(probe2.get("result"), dict):
            r2 = probe2["result"]
            img = r2.get("data") or r2.get("image") or r2.get("png")
        if img and isinstance(img, str) and len(img) > 1000:
            import base64 as _b
            try:
                raw = _b.b64decode(img.split(",", 1)[1]) if "," in img[:64] else _b.b64decode(img)
                import os as _os, time as _tm
                _shot = "/tmp/cua_shot_%d_%d.png" % (_os.getpid(), int(_tm.time() * 1000))
                _tmp = _shot + ".part"
                with open(_tmp, "wb") as f:
                    f.write(raw)
                _os.replace(_tmp, _shot)          # 原子落盘, 防并发覆盖
                raw_len = len(raw)
                for k in ("data", "image", "png"):
                    if k in r2:
                        r2[k] = _shot
                r2["dataBytes"] = raw_len
                line2 = json.dumps(probe2).encode()
            except Exception:
                pass
        out_lines.append(line2)
    if m2 == "getApp" and line2:
        try:
            handle = json.loads(line2)["result"]["appHandle"]
        except Exception:
            pass
sys.stdout.buffer.write(__import__("base64").b64encode(b"\n".join(out_lines)[:16777216]))
"""


def _remote_call(runtime_key: str, method: str, params: dict, timeout: int = 90) -> str:
    """把最小客户端经 ssh 送到艾尔执行, 返回原始 JSON 行。"""
    import base64
    payload = base64.b64encode(REMOTE_CLIENT.encode()).decode()
    reqs = json.dumps([{"method": method, "params": params}])
    args = "'%s' 'seq' '{}' '%s'" % (runtime_key, reqs.replace("'", "'\\''"))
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


WOW_APP = '/Applications/World of Warcraft/_forever_/World of Warcraft.app'


def call(method: str, params: dict | None = None, timeout: int = 90,
         steps: list | None = None) -> dict:
    key = discover()
    if not key:
        raise RuntimeError('cua_bridge: 未发现 ready 记录(runtimeKey)')
    if steps is not None:
        # 多步序列: 一次连接内顺序执行, $APP_HANDLE 占位符由 getApp 步回填
        reqs = json.dumps(steps)
        args = "'%s' 'seq' '{}' '%s'" % (key, reqs.replace("'", "'\\''"))
        cmd = ("echo %s | base64 -d | python3 - %s" % (
            __import__('base64').b64encode(REMOTE_CLIENT.encode()).decode(), args))
        rc, out, err = _ssh(cmd, timeout=timeout)
        raw = (out or '').strip()
        try:
            b64 = ''.join(raw.split())          # ssh 层可能折行/夹空行
            lines = [json.loads(l) for l in base64.b64decode(b64).decode('utf-8', 'replace').splitlines() if l.strip()]
        except Exception as e:
            return {'raw': raw[:2000], 'err': repr(e)}
        # 返回最后一步结果, 附带全部步骤
        return {'steps': lines, 'last': lines[-1] if lines else None}
    if params and '$APP_HANDLE' in json.dumps(params):
        steps = [{'method': 'getApp', 'params': {'selector': WOW_APP}},
                 {'method': method, 'params': params}]
        return call(method, params, timeout=timeout, steps=steps)
    raw = _remote_call(key, method, params or {}, timeout=timeout)
    if raw.startswith('HANDSHAKE_REJECTED'):
        raise RuntimeError(raw[:200])
    try:
        data = json.loads(raw.splitlines()[-1])
    except Exception:
        return {'raw': raw[:2000]}
    # applicationIcon 是巨型 base64 PNG, 只占字节数——剥掉再回
    res = data.get('result')
    if isinstance(res, dict) and 'applicationIcon' in res:
        res['applicationIcon'] = '<stripped:%d bytes>' % len(res['applicationIcon'])
    return data


def wow_state(params: dict | None = None) -> dict:
    """一步拿 Wow 的 AX 状态(getApp 自动前置)。返回 {'elements': [...]}。"""
    p = {'appHandle': '$APP_HANDLE', 'maxElements': 2000, 'maxDepth': 24}
    p.update(params or {})
    r = call('getState', p)
    res = (r.get('last') or {}).get('result') or {}
    return {'elements': res.get('elements') or [], 'raw': r}


def wow_activate() -> dict:
    """把 Wow 抢到前台(经 helper AX 权限, 绕开 -1719)。"""
    r = call('activate', {'appHandle': '$APP_HANDLE'})
    res = (r.get('last') or {}).get('result') or {}
    fg = res.get('foreground') or {}
    return {'dispatched': res.get('dispatched'),
            'frontPid': (fg.get('after') or {}).get('frontPid')}


WOW_COORD_NOTE = ('坐标系: 视觉=物理fb(2880x1800) → 逻辑=/2 → 窗口内=(-bounds原点). '
                  '窗182 bounds 由 listWindows 实时取, 勿硬编码。')


def wow_click_window_point(win_pt: tuple, window_id: str = '182') -> dict:
    """点 WoW 窗口内的点: 同连接 getState(建快照)→mouseMove→click。"""
    x, y = int(win_pt[0]), int(win_pt[1])
    steps = [
        {'method': 'getApp', 'params': {'selector': WOW_APP}},
        {'method': 'getState', 'params': {'appHandle': '$APP_HANDLE',
         'windowId': window_id, 'maxElements': 2000, 'maxDepth': 24}},
        {'method': 'mouseMove', 'params': {'appHandle': '$APP_HANDLE',
         'windowId': window_id, 'x': x, 'y': y, 'useSystemInput': True}},
        {'method': 'click', 'params': {'appHandle': '$APP_HANDLE',
         'windowId': window_id, 'x': x, 'y': y, 'useSystemInput': True}},
    ]
    r = call('seq', {}, steps=steps)
    lines = r.get('steps') or []
    ok = len(lines) >= 5 and '"dispatched": true' in json.dumps(lines[-1])
    return {'ok': ok, 'click': lines[-1] if lines else None}


def wow_press_key(key: str, use_system: bool = True) -> dict:
    """向 WoW 发按键(系级, 用于游戏内键位)。"""
    steps = [
        {'method': 'getApp', 'params': {'selector': WOW_APP}},
        {'method': 'pressKey', 'params': {'appHandle': '$APP_HANDLE',
         'key': key, 'useSystemInput': use_system}},
    ]
    r = call('seq', {}, steps=steps)
    lines = r.get('steps') or []
    return {'last': lines[-1] if lines else None}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 1
    method = argv[1]
    if method == 'wowState':
        params = json.loads(argv[2]) if len(argv) > 2 else {}
        res = wow_state(params)
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        print(json.dumps({'n': len(res['elements']),
                          'elements': [{k: e.get(k) for k in ('elementId','role','title','value','bounds')}
                                       for e in res['elements']]}, ensure_ascii=False)[:8000])
        return 0
    if method == 'wowClick':
        # 用法: wowClick <window_pt_x> <window_pt_y> [windowId]
        x, y = int(argv[2]), int(argv[3])
        wid = argv[4] if len(argv) > 4 else '182'
        res = wow_click_window_point((x, y), wid)
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        print(json.dumps(res, ensure_ascii=False))
        return 0
    if method == 'wowKey':
        res = wow_press_key(argv[2])
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        print(json.dumps(res, ensure_ascii=False))
        return 0
    if method == 'wowActivate':
        res = wow_activate()
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        print(json.dumps(res, ensure_ascii=False))
        return 0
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
