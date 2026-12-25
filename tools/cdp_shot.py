#!/usr/bin/env python3
# cdp_shot.py — capture screenshot via ZCode bridge, save to /tmp/screen.png (chunked fetch)
import socket, base64, os, json, struct, urllib.request

def cdp_eval(js, timeout=25):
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
            raise IOError('no upgrade')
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
                        s.close()
                        res = msg.get('result', {}).get('result', {})
                        if 'exceptionDetails' in msg.get('result', {}):
                            return ('EXC', json.dumps(msg['result']['exceptionDetails'])[:300])
                        return ('OK', res.get('value'))
        except json.JSONDecodeError:
            continue
    s.close()
    return ('TIMEOUT', None)

# 1) capture into global
st, v = cdp_eval("window.__shot ? window.__shot.length : window.zcode.captureWindowScreenshot().then(r=>{window.__shot=r.dataBase64; return r.dataBase64.length})")
print('capture:', st, v)
if st != 'OK':
    sys.exit(1)
total = int(v)
# 2) chunked fetch
out = bytearray()
CH = 60000
pos = 0
while pos < total:
    end = min(pos + CH, total)
    st, chunk = cdp_eval(f"window.__shot.slice({pos},{end})")
    if st != 'OK' or chunk is None:
        print('chunk fail at', pos, st, str(chunk)[:100])
        sys.exit(1)
    out += chunk.encode()
    pos = end
print('fetched', len(out))
png = base64.b64decode(bytes(out))
open('/tmp/screen.png', 'wb').write(png)
print('saved /tmp/screen.png', len(png))

