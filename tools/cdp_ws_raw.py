#!/usr/bin/env python3
# cdp_ws_raw.py — raw CDP over /json/version browser WS: Target.getTargets + create, eval via sessionId
import socket, base64, os, json, struct, urllib.request, sys

def ws_connect(hp, path):
    s = socket.create_connection(hp, timeout=15)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (f"GET {path} HTTP/1.1\r\nHost: {hp[0]}:{hp[1]}\r\nUpgrade: websocket\r\n"
           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
    s.sendall(req.encode())
    resp = b''
    while b'\r\n\r\n' not in resp:
        chunk = s.recv(4096)
        if not chunk:
            raise IOError('no upgrade')
        resp += chunk
    return s

def send(s, mid, method, params=None, sid=None):
    payload = {'id': mid, 'method': method, 'params': params or {}}
    if sid:
        payload['sessionId'] = sid
    payload = json.dumps(payload).encode()
    mask = os.urandom(4)
    frame = b'\x81'
    n = len(payload)
    if n < 126:
        frame += bytes([0x80 | n])
    elif n < 65536:
        frame += bytes([0x80 | 126]) + struct.pack('>H', n)
    else:
        frame += bytes([0x80 | 127]) + struct.pack('>Q', n)
    frame += mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    s.sendall(frame)

def recv_msg(s, timeout=20):
    s.settimeout(timeout)
    buf = b''
    try:
        while True:
            chunk = s.recv(262144)
            if not chunk:
                return None
            buf += chunk
            # parse one WS frame
            if len(buf) < 2:
                continue
            ln = buf[1] & 0x7F
            off = 2
            if ln == 126:
                if len(buf) < 4: continue
                ln = struct.unpack('>H', buf[2:4])[0]; off = 4
            elif ln == 127:
                if len(buf) < 10: continue
                ln = struct.unpack('>Q', buf[2:10])[0]; off = 10
            if len(buf) >= off + ln:
                data = buf[off:off+ln]
                # unmask if masked
                if buf[1] & 0x80:
                    mk = buf[off-4:off]
                    data = bytes(b ^ mk[i % 4] for i, b in enumerate(data))
                return json.loads(data)
    except socket.timeout:
        return None

ver = json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json/version', timeout=5).read())
ws = ver['webSocketDebuggerUrl']
hp, path = ws[5:].split('/', 1)
hp = hp.split(':')
hp = (hp[0], int(hp[1]))
path = '/' + path
s = ws_connect(hp, path)
send(s, 1, 'Target.getTargets')
m = recv_msg(s)
targets = m.get('result', {}).get('targetInfos', [])
for t in targets:
    print('TGT', t.get('type'), t.get('url', '')[:60], 'attached=', t.get('attached'))
# find page
page = None
for t in targets:
    if t.get('type') == 'page' and 'index.html' in t.get('url', ''):
        page = t
        break
if not page:
    print('NO_PAGE')
    sys.exit(1)
send(s, 2, 'Target.attachToTarget', {'targetId': page['targetId'], 'flatten': True})
sid = None
for _ in range(5):
    m = recv_msg(s)
    if not m:
        break
    if m.get('method') == 'Target.attachedToTarget':
        sid = m['params'].get('sessionId')
        break
    if m.get('id') == 2 and m.get('result', {}).get('sessionId'):
        sid = m['result']['sessionId']
        break
print('SID', sid)
js = sys.argv[1] if len(sys.argv) > 1 else '1+1'
method = 'Runtime.evaluate'
params = {'expression': js, 'returnByValue': True, 'awaitPromise': True}
if js == 'SHOT':
    method = 'Page.captureScreenshot'
    params = {}
send(s, 3, method, params, sid=sid)
s.settimeout(25)
buf = b''
result = None
try:
    while True:
        chunk = s.recv(262144)
        if not chunk:
            break
        buf += chunk
        while True:
            if len(buf) < 2:
                break
            ln = buf[1] & 0x7F
            off = 2
            if ln == 126:
                if len(buf) < 4: break
                ln = struct.unpack('>H', buf[2:4])[0]; off = 4
            elif ln == 127:
                if len(buf) < 10: break
                ln = struct.unpack('>Q', buf[2:10])[0]; off = 10
            if len(buf) < off + ln:
                break
            data = buf[off:off+ln]
            rest = buf[off+ln:]
            if buf[1] & 0x80:
                mk = buf[off-4:off]
                data = bytes(b ^ mk[i % 4] for i, b in enumerate(data))
            buf = rest
            try:
                msg = json.loads(data)
            except Exception:
                continue
            if msg.get('id') == 3:
                res = msg.get('result', {}).get('result', {})
                result = res.get('value') if 'value' in res else json.dumps(msg)[:400]
                break
            elif msg.get('method'):
                pass  # skip events
            else:
                result = 'OTHER ' + json.dumps(msg)[:300]
                break
        if result is not None:
            break
except socket.timeout:
    pass
print('EVAL', result)
s.close()
