# zlib-encoding grab of central 1440x900 - READ ONLY
import socket, struct, time, sys, threading, zlib
from Crypto.Cipher import DES
from PIL import Image

HOST = '192.168.1.12'
PASSWORDS = open(__file__+".pw").read().split()  # 明文口令不入库: 同名 .pw 文件本地存放(gitignore)
OUT = '_air_zlib.png'
DEADLINE = 240
X0, Y0, RW, RH = 0, 0, 1440, 900

def vnc_key(pw):
    pw = (pw + '\0' * 8)[:8].encode('latin1')
    k = bytearray(8)
    for i in range(8):
        r = 0
        for j in range(8):
            if pw[i] & (1 << j):
                r |= 1 << (7 - j)
        k[i] = r
    return bytes(k)

def rd(s, n):
    d = b''
    while len(d) < n:
        c = s.recv(n - len(d))
        if not c:
            raise IOError('closed waiting %d, got %d' % (n, len(d)))
        d += c
    return d

result = {'err': 'not run'}

def worker():
    t0 = time.time()
    def P(*a):
        print('[%6.1fs]' % (time.time() - t0), *a, flush=True)
    s = socket.create_connection((HOST, 5900), timeout=30)
    s.recv(12)
    s.sendall(b'RFB 003.008\n')
    n = s.recv(1)[0]
    s.recv(n)
    s.sendall(b'\x02')
    chal = rd(s, 16)
    for pw in PASSWORDS:
        c = DES.new(vnc_key(pw), DES.MODE_ECB)
        s.sendall(c.encrypt(chal))
        if struct.unpack('>I', s.recv(4))[0] == 0:
            P('auth OK with pw #%d' % (PASSWORDS.index(pw) + 1))
            break
    else:
        raise IOError('all passwords failed')
    s.sendall(b'\x01')
    si = rd(s, 24)
    W, H = struct.unpack('>HH', si[:4])
    P('server %dx%d' % (W, H))
    nlen = struct.unpack('>I', si[20:24])[0]
    rd(s, nlen)
    s.sendall(struct.pack('>BxH', 2, 2) + struct.pack('>ii', 6, -239))  # zlib + cursor
    P('negotiated zlib+cursor (32bpp default)')
    s.sendall(struct.pack('>BBHHHH', 3, 0, X0, Y0, RW, RH))
    img = Image.new('RGB', (RW, RH))
    got = 0
    t_last = time.time()
    while got < RW * RH:
        if time.time() - t0 > DEADLINE:
            raise TimeoutError('deadline, %d/%d px' % (got, RW * RH))
        msg = rd(s, 1)[0]
        if msg == 0:
            rd(s, 1)
            nr = struct.unpack('>H', rd(s, 2))[0]
            for i in range(nr):
                rx, ry, r2, c2, enc = struct.unpack('>HHHHi', rd(s, 12))
                if enc == 6:
                    zl = struct.unpack('>I', rd(s, 4))[0]
                    d = rd(s, zl)
                    try:
                        raw = zlib.decompress(d)
                        im = Image.frombytes('RGB', (r2, c2), raw, 'raw', 'BGRX')
                        img.paste(im, (rx - X0, ry - Y0))
                        got += r2 * c2
                        P('zlib rect (%d,%d) %dx%d, %dB compressed' % (rx, ry, r2, c2, zl))
                    except Exception as e:
                        P('zlib decode fail: %s (%d bytes in)' % (e, len(raw) if 'raw' in dir() else 0))
                elif enc == 0:
                    d = rd(s, r2 * c2 * 4)
                    im = Image.frombytes('RGB', (r2, c2), d, 'raw', 'BGRX')
                    img.paste(im, (rx - X0, ry - Y0))
                    got += r2 * c2
                    P('raw rect (%d,%d) %dx%d' % (rx, ry, r2, c2))
                elif enc == -239:
                    rd(s, r2 * c2 * 4)
                    rd(s, ((r2 + 7) // 8) * c2 * 2)
                    P('cursor rect %dx%d' % (r2, c2))
                else:
                    P('unknown enc %d %dx%d at (%d,%d)' % (enc, r2, c2, rx, ry))
        elif msg == 1:
            rd(s, 1)
        elif msg == 2:
            rd(s, 3)
            l = struct.unpack('>I', rd(s, 4))[0]
            rd(s, l)
        else:
            P('unexpected msg %d' % msg)
        if time.time() - t_last > 30:
            P('... %d/%d px' % (got, RW * RH))
            t_last = time.time()
    img.save(OUT)
    import os
    P('SAVED %s (%d bytes)' % (OUT, os.path.getsize(OUT)))
    result['err'] = None

th = threading.Thread(target=worker, daemon=True)
th.start()
th.join(DEADLINE + 20)
if result['err'] is not None:
    print('FAILED:', result['err'], flush=True)
    sys.exit(1)
print('OK', flush=True)
