#!/usr/bin/env python3
# act.py — 直接注入通道助手（吞吐工程师，2026-12-26）
# 通道：WIN → air_ssh → /tmp/vision2.cmd → eye_server.js(MCP twin) → broker.sock → CUA helper(TCC granted)
# 绕开 ZCode agent：无 LLM 拒单、无思考延迟。单动作 ~1.7-2.7s。
#
# 用法（bundle_id 缺省 = 魔兽世界 com.blizzard.worldofwarcraft）：
#   python tools/act.py key   <key>  [bundle_id]   # 按键 chord: tab/1/w/f/escape/return/shift+e ...
#   python tools/act.py click <x> <y> [bundle_id]  # 点击，坐标=ocrall.swift 的 1440x900 值（左上原点）
#   python tools/act.py type  <text> [bundle_id]   # 打字（不自动回车；回车用 key return）
#   python tools/act.py hold  <key> <seconds> [bundle_id]  # 按住键 N 秒（hold_key_to_app，格式待 helper 实测）
#   python tools/act.py raw   '<method> <json>'    # 万能探针，如 raw 'capture_app {"app_ref":{"bundle_id":"com.blizzard.worldofwarcraft"},"include_screenshot":true}'
#   python tools/act.py shot  [bundle_id]          # F13 截图→cp /tmp/wow_shot.jpg→swift OCR（立即，防 shotcleaner 45s 清理）
#
# 纪律：一次一条命令，等本脚本返回 ok 再发下一条（ZCode/eye 队列不支持并发，连发会卡输入框）。
import subprocess, sys, base64, json, time

WOW = 'com.blizzard.worldofwarcraft'
AIR = ['python', 'tools/air_ssh.py']

def ssh(cmd, timeout=70):
    r = subprocess.run(AIR + [cmd], capture_output=True, text=True, timeout=timeout,
                       encoding='utf-8', errors='replace')
    return ((r.stdout or '') + (r.stderr or '')).strip()

def _send(mac_script, timeout=70):
    return ssh(mac_script, timeout)

def send_method(method, params, wait_s=18):
    """写 .cmd（base64 避引号），Mac 侧轮询 status 变化（最多 wait_s），回最终 status。"""
    raw_cmd = 'raw %s %s' % (method, json.dumps(params, separators=(',', ':')))
    b64 = base64.b64encode(raw_cmd.encode()).decode()
    # Mac 侧：记录旧 status → 写新 cmd → 轮询直到变化或超时 → 打印新 status
    mac = (
        "OLD=$(cat /tmp/vision2.status 2>/dev/null); "
        "echo '%s' | base64 -D > /tmp/vision2.cmd; "
        "for i in $(seq 1 %d); do sleep 0.5; NOW=$(cat /tmp/vision2.status 2>/dev/null); "
        "[ \"$NOW\" != \"$OLD\" ] && break; done; "
        "cat /tmp/vision2.status" % (b64, int(wait_s * 2))
    )
    return _send(mac, timeout=wait_s + 25)

def ok(status_text):
    try:
        return json.loads(status_text).get('ok') is True
    except Exception:
        return False

def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return 2
    m = a[0].lower()
    bid = WOW
    if m == 'key':
        if len(a) < 2: print('need key'); return 2
        key = a[1]; bid = a[2] if len(a) > 2 else WOW
        st = send_method('press_key_to_app', {'app_ref': {'bundle_id': bid}, 'text': key})
    elif m == 'click':
        if len(a) < 3: print('need x y'); return 2
        bid = a[3] if len(a) > 3 else WOW
        st = send_method('click', {'app_ref': {'bundle_id': bid}, 'point': {'x': float(a[1]), 'y': float(a[2])}})
    elif m == 'type':
        if len(a) < 2: print('need text'); return 2
        text = a[1]; bid = a[2] if len(a) > 2 else WOW
        st = send_method('type_text_to_app', {'app_ref': {'bundle_id': bid}, 'text': text})
    elif m == 'hold':
        if len(a) < 3: print('need key seconds'); return 2
        key = a[1]; secs = a[2]; bid = a[3] if len(a) > 3 else WOW
        st = send_method('hold_key_to_app', {'app_ref': {'bundle_id': bid}, 'text': key, 'duration': float(secs)})
    elif m == 'raw':
        if len(a) < 2: print("need '<method> <json>'"); return 2
        parts = a[1].split(' ', 1)
        meth = parts[0]; params = json.loads(parts[1]) if len(parts) > 1 else {}
        st = send_method(meth, params)
    elif m == 'shot':
        bid = a[1] if len(a) > 1 else WOW
        # F13 → 等截图落地 → cp 最新 → OCR（一条 ssh 内联，防 shotcleaner）
        f13 = base64.b64encode(('raw press_key_to_app %s' % json.dumps({'app_ref': {'bundle_id': bid}, 'text': 'f13'}, separators=(',', ':'))).encode()).decode()
        mac = ("echo '%s' | base64 -D > /tmp/vision2.cmd; sleep 2.5; "
               "cd '/Applications/World of Warcraft/_forever_/Screenshots/' 2>/dev/null && "
               "NEW=$(ls -t *.jpg 2>/dev/null | head -1) && cp \"$NEW\" /tmp/wow_shot.jpg && "
               "swift /tmp/ocrall.swift /tmp/wow_shot.jpg 2>&1 | head -40" % f13)
        print(_send(mac, timeout=60))
        return 0
    else:
        print('unknown cmd: ' + m); return 2
    tag = 'OK ' if ok(st) else 'FAIL'
    print('[%s] %s' % (tag, st[:600]))
    return 0 if ok(st) else 1

if __name__ == '__main__':
    sys.exit(main())