#!/usr/bin/env python3
# cdp_toogle2.py — simpler probe of ZCode permission chips
import socket, base64, os, json, struct, urllib.request, sys

def ws_call(s, mid, method, params, timeout=25):
    payload = json.dumps({'id': mid, 'method': method, 'params': params}).encode()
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
            return None
        if not chunk:
            return None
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
                    if msg.get('id') == mid:
                        return msg
        except json.JSONDecodeError:
            continue

targets = json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=5).read())
tgt = None
for t in targets:
    if t.get('type') == 'page' and 'index.html' in t.get('url', ''):
        tgt = t; break
if not tgt:
    tgt = targets[0]
wsurl = tgt['webSocketDebuggerUrl']
hp, path = wsurl[5:].split('/', 1)
path = '/' + path
h, p = hp.split(':')
s = socket.create_connection((h, int(p)), timeout=15)
key = base64.b64encode(os.urandom(16)).decode()
req = (f"GET {path} HTTP/1.1\r\nHost: {hp}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
       f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
s.sendall(req.encode())
resp = b''
while b'\r\n\r\n' not in resp:
    chunk = s.recv(4096)
    if not chunk:
        raise IOError('no upgrade')
    resp += chunk

JS = r"""(()=>{const out=[];for(const e of Array.from(document.querySelectorAll('*'))){const t=(e.textContent||'').trim(); if(t.length<30&&(t.includes('完全访问')||t.includes('电脑操作')||t.includes('Tuan'))){out.push([e.tagName, t, (e.className||'').slice(0,70), e.getAttribute('aria-checked')||'', e.getAttribute('aria-pressed')||'', e.getAttribute('aria-label')||'']);}}return JSON.stringify(out).slice(0,1500);})()"""
r = ws_call(s, 1, 'Runtime.evaluate', {'expression': JS, 'returnByValue': True})
res = r.get('result', {}) if r else {}
val = res.get('result', {}).get('value') if isinstance(res.get('result', {}), dict) else None
print('TOGGLES:', str(val)[:1200] if val else ('EXC:' + str(res)[:400]))
s.close()
