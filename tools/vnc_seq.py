#!/usr/bin/env python3
# vnc_seq.py — 保持连接的 VNC 驱动: python vnc_seq.py "click:30,24;sleep:1.5;grab:out.png;key:esc"
import socket, struct, sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
from vnc_ev import connect, pointer, keyev, KEYS

s = connect()
print('connected', flush=True)

def grab_region(s, x, y, w, h, path):
    # request full (non-incremental) update of a rect via SetFBU + incremental req
    # Apple VNC supports single-rect update request via FBUpdate with increment=0? Use standard:
    s.sendall(struct.pack('>BBHHHH', 3, 0, x, y, w, h))  # FramebufferUpdateRequest non-incremental
    time.sleep(0.05)
    s.sendall(struct.pack('>BBHHHH', 3, 0, x, y, w, h))
    # read messages
    deadline = time.time() + 25
    data = b''
    while time.time() < deadline:
        s.settimeout(5)
        try:
            b = s.recv(65536)
        except socket.timeout:
            break
        if not b:
            break
        data += b
        if len(data) > (w * h * 4) // 2:
            break
    open(path, 'wb').write(data)
    print('raw bytes', len(data), '->', path, flush=True)

for act in sys.argv[1].split(';'):
    act = act.strip()
    if not act:
        continue
    kind, _, val = act.partition(':')
    if kind == 'click':
        x, y = map(int, val.split(','))
        pointer(s, x, y, 0); time.sleep(0.1)
        pointer(s, x, y, 1); time.sleep(0.12)
        pointer(s, x, y, 0)
        print('click', x, y, flush=True)
    elif kind == 'move':
        x, y = map(int, val.split(','))
        pointer(s, x, y, 0)
        print('move', x, y, flush=True)
    elif kind == 'key':
        keyev(s, KEYS.get(val.lower(), 0xFF0D), True); time.sleep(0.08)
        keyev(s, KEYS.get(val.lower(), 0xFF0D), False)
        print('key', val, flush=True)
    elif kind == 'sleep':
        time.sleep(float(val))
    elif kind == 'grab':
        p = val.split(',')
        x, y, w, h = map(int, p[:4])
        grab_region(s, x, y, w, h, p[4])
time.sleep(1.0)
s.close()
print('done', flush=True)
