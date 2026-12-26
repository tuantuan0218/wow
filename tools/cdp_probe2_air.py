#!/usr/bin/env python3
# cdp_probe2_air.py — probe ZCode bridge API + input elements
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

def connect():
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
    return s

def ev(s, mid, expr):
    r = ws_call(s, mid, 'Runtime.evaluate', {'expression': expr, 'returnByValue': True}, timeout=30)
    if not r:
        return 'TIMEOUT'
    return str(r.get('result', {}).get('result', {}).get('value'))[:2500]

s = connect()
print('ZKEYS:', ev(s, 1, "JSON.stringify(Object.keys(window.zcode||{}).slice(0,60))"))
print('INPUTS:', ev(s, 2, r"""JSON.stringify(Array.from(document.querySelectorAll('*')).filter(e=>e.getAttribute('contenteditable')||['TEXTAREA','INPUT'].includes(e.tagName)||e.getAttribute('role')==='textbox').slice(0,15).map(e=>[e.tagName,e.getAttribute('contenteditable')||'',e.getAttribute('role')||'',(e.className||'').slice(0,30),(e.placeholder||'').slice(0,30),(e.textContent||'').slice(0,30)]))"""))
s.close()
