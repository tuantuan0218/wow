#!/usr/bin/env python3
# cdp_dispatch_air.py — dispatch a ZCode task via CDP page-level Input (no TCC needed)
import socket, base64, os, json, struct, urllib.request, sys

TEXT = sys.argv[1] if len(sys.argv) > 1 else "用电脑操作工具截一张当前屏幕的截图"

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

s = connect()
FOCUS = r"""(()=>{const els=Array.from(document.querySelectorAll('*')).filter(e=>e.getAttribute('contenteditable')||e.tagName==='TEXTAREA'||e.getAttribute('role')==='textbox'); const e=els[0]; if(!e) return 'no-input'; e.focus(); return 'focused:'+e.tagName+':'+(e.className||'').slice(0,20);})()"""
r = ws_call(s, 1, 'Runtime.evaluate', {'expression': FOCUS, 'returnByValue': True})
print('focus:', str(r.get('result', {}).get('result', {}).get('value'))[:120] if r else 'TIMEOUT')
r = ws_call(s, 2, 'Input.insertText', {'text': TEXT})
print('insert:', 'ok' if r else 'TIMEOUT')
r = ws_call(s, 3, 'Input.dispatchKeyEvent', {'type': 'rawKeyDown', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13})
r = ws_call(s, 4, 'Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13})
print('enter: ok')
r = ws_call(s, 5, 'Runtime.evaluate', {'expression': "document.body.innerText.replace(/\\s+/g,' ').slice(0,400)", 'returnByValue': True}, timeout=30)
print('body:', str(r.get('result', {}).get('result', {}).get('value'))[:400] if r else 'TIMEOUT')
s.close()
