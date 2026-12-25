#!/usr/bin/env python3
# cdp_eval.py — run JS in ZCode renderer via CDP, print result value
import socket, base64, os, json, struct, urllib.request, sys

js = sys.argv[1] if len(sys.argv) > 1 else '1+1'
timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 20

targets = json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=5).read())
tgt = None
for t in targets:
    if t.get('type') == 'page' and 'index.html' in t.get('url', ''):
        tgt = t
        break
if not tgt:
    tgt = targets[0]
wsurl = tgt['webSocketDebuggerUrl']
hp, path = wsurl[5:].split('/', 1)
path = '/' + path
h, p = hp.split(':')
s = socket.create_connection((h, int(p)), timeout=timeout)
key = base64.b64encode(os.urandom(16)).decode()
req = (f"GET {path} HTTP/1.1\r\nHost: {hp}\r\nUpgrade: websocket\r\n"
       f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
s.sendall(req.encode())
resp = b''
while b'\r\n\r\n' not in resp:
    chunk = s.recv(4096)
    if not chunk:
        raise SystemExit('no upgrade')
    resp += chunk
payload = json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                      'params': {'expression': js, 'returnByValue': True, 'awaitPromise': True}}).encode()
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
data = b''
s.settimeout(timeout)
result = ('TIMEOUT', None)
while True:
    try:
        chunk = s.recv(262144)
    except socket.timeout:
        break
    if not chunk:
        break
    data += chunk
    try:
        body = data.split(b'\r\n\r\n', 1)[-1]
        if len(body) >= 2:
            ln = body[1] & 0x7F
            off = 2
            if ln == 126:
                ln = struct.unpack('>H', body[2:4])[0]; off = 4
            elif ln == 127:
                ln = struct.unpack('>Q', body[2:10])[0]; off = 10
            if len(body) >= off + ln:
                msg = json.loads(body[off:off + ln])
                if msg.get('id') == 1:
                    res = msg.get('result', {}).get('result', {})
                    if 'exceptionDetails' in msg.get('result', {}):
                        result = ('EXC', json.dumps(msg['result']['exceptionDetails'])[:400])
                    else:
                        result = ('OK', res.get('value'))
                    break
    except json.JSONDecodeError:
        continue
s.close()
st, v = result
if st == 'OK' and isinstance(v, str) and len(v) > 3000:
    v = v[:3000] + f'...[{len(v)} chars total]'
print(st, v)
