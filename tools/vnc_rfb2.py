# vnc_rfb2.py — robust RFB reader (handles FBUpdate/SetColourMap/Bell/CutText) + helpers
import socket, struct, sys, time

HOST = '192.168.1.12'
PW = "kl;'"

def vnc_key(pw):
    pw = (pw + '\0'*8)[:8].encode('latin1'); k = bytearray(8)
    for i in range(8):
        r = 0
        for j in range(8):
            if pw[i] & (1 << j): r |= 1 << (7 - j)
        k[i] = r
    return bytes(k)

def rd(s, n):
    d = b''
    while len(d) < n:
        c = s.recv(n - len(d))
        if not c: raise IOError('closed')
        d += c
    return d

def connect_raw(timeout=30):
    from Crypto.Cipher import DES
    s = socket.create_connection((HOST, 5900), timeout=20)
    s.settimeout(timeout)
    banner = s.recv(16); s.sendall(banner)
    resp = s.recv(64); n = resp[0]; types = [resp[1+i] for i in range(n)]
    types.index(2); s.sendall(bytes([2]))
    chal = s.recv(16)
    c = DES.new(vnc_key(PW), DES.MODE_ECB)
    s.sendall(c.encrypt(chal))
    r = s.recv(4); assert struct.unpack('>I', r)[0] == 0, 'auth fail'
    s.sendall(b'\x01')
    si = b''
    while len(si) < 24: si += s.recv(24 - len(si))
    w, h = struct.unpack('>HH', si[:4])
    nlen = struct.unpack('>I', si[20:24])[0]
    while nlen > 0:
        c2 = s.recv(nlen); nlen -= len(c2)
    s.sendall(struct.pack('>BxH', 2, 1) + struct.pack('>i', 0))   # raw only
    return s, w, h

def grab_rect(s, x, y, rw, rh, max_rounds=3):
    """Request region, collect FBUpdate rects. Returns (frames, seen_msgs).
    frames: list of (rx, ry, w, h, bytes_RGBA_data)"""
    s.sendall(struct.pack('>BBHHHH', 3, 0, x, y, rw, rh))
    seen = []
    for rnd in range(max_rounds):
        frames = []
        while True:
            t = rd(s, 1)[0]
            if t == 0:
                hdr = rd(s, 3); nrect = struct.unpack('>H', hdr[1:3])[0]
                for i in range(nrect):
                    rh_ = rd(s, 12)
                    rx, ry, rw_, rh2_, enc = struct.unpack('>HHHHi', rh_)
                    if enc == 0:
                        data = rd(s, rw_ * rh2_ * 4)
                        frames.append((rx, ry, rw_, rh2_, data))
                    elif enc == 6 or enc == 5:
                        # unexpected (we asked raw); consume isn't trivial -> bail
                        raise IOError(f'got enc {enc} in raw mode')
                    elif enc == -239:
                        continue
                    else:
                        raise IOError(f'enc {enc}')
                seen.append('FBU')
                break
            elif t == 1:
                hdr = rd(s, 5); first, n = struct.unpack('>HH', hdr[1:5]); rd(s, n * 6)
                seen.append('COLOURMAP')
            elif t == 2:
                seen.append('BELL')
            elif t == 3:
                hdr = rd(s, 5); ln = struct.unpack('>I', hdr[1:5])[0]; txt = rd(s, ln)
                seen.append('CUTTEXT:' + repr(txt[:80]))
            else:
                seen.append(f'UNKNOWN:{t}')
                raise IOError(f'unknown msg {t}')
        if frames:
            return frames, seen
    return [], seen

def save_frames(frames, name):
    from PIL import Image
    if not frames: raise IOError('no frames')
    minx = min(f[0] for f in frames); miny = min(f[1] for f in frames)
    cw = max(f[0] + f[2] for f in frames) - minx
    ch = max(f[1] + f[3] for f in frames) - miny
    px = bytearray(cw * ch * 4)
    for (rx, ry, rw_, rh_, data) in frames:
        for row in range(rh_):
            dy = ((ry - miny + row) * cw + (rx - minx)) * 4
            px[dy:dy + rw_ * 4] = data[row * rw_ * 4:(row + 1) * rw_ * 4]
    img = Image.frombytes('RGB', (cw, ch), bytes(px), 'raw', 'BGRX')
    img.save(name)
    return (cw, ch, minx, miny)

def click(s, x, y, btn=1):
    s.sendall(struct.pack('>BBHH', 5, btn, x, y))
    time.sleep(0.06)
    s.sendall(struct.pack('>BBHH', 5, 0, x, y))

def key(s, code, down=True):
    s.sendall(struct.pack('>BBHI', 4, 1 if down else 0, 0, code))
