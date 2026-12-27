# Sub-rect grab: 8bpp or 32bpp small tiles, incremental - READ ONLY
import socket, struct, time, sys, threading
from Crypto.Cipher import DES
from PIL import Image

HOST = '192.168.1.12'
PASSWORDS = open(__file__+".pw").read().split()  # 明文口令不入库: 同名 .pw 文件本地存放(gitignore)
OUT = '_air_rect.png'
DEADLINE = 200
# crop window: central area
X0, Y0, RW, RH = 0, 0, 1440, 450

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

result = {'err': 'not run'}

def worker():
    t0 = time.time()
    def P(*a):
        print('[%6.1fs]' % (time.time() - t0), *a, flush=True)
    s = socket.create_connection((HOST, 5900), timeout=20)
    s.recv(12)
    s.sendall(b'RFB 003.008\n')
    n = s.recv(1)[0]
    s.recv(n)
    s.sendall(b'\x02')
    chal = b''
    while len(chal) < 16:
        c = s.recv(16 - len(chal))
        if not c:
            raise IOError('closed waiting challenge')
        chal += c
    for pw in PASSWORDS:
        c = DES.new(vnc_key(pw), DES.MODE_ECB)
        s.sendall(c.encrypt(chal))
        if struct.unpack('>I', s.recv(4))[0] == 0:
            P('auth OK with pw #%d' % (PASSWORDS.index(pw) + 1))
            break
    else:
        raise IOError('all passwords failed')
    s.sendall(b'\x01')
    si = b''
    while len(si) < 24:
        d = s.recv(24 - len(si))
        if not d:
            raise IOError('closed waiting server init')
        si += d
    W, H = struct.unpack('>HH', si[:4])
    P('server %dx%d' % (W, H))
    nlen = struct.unpack('>I', si[20:24])[0]
    s.recv(nlen)

    # SetPixelFormat: 8bpp 3:3:2
    s.sendall(struct.pack('>BBBBHHHBBBxxx', 32, 24, 1, 0, 255, 255, 255, 16, 8, 0))
    # SetEncodings Raw only
    s.sendall(struct.pack('>BxH', 2, 1) + struct.pack('>i', 0))
    P('negotiated 32bpp + Raw')

    img = Image.new('RGB', (RW, RH))
    got_any = False
    for ty in range(Y0, Y0 + RH, 450):
        for tx in range(X0, X0 + RW, 720):
            rw = min(720, X0 + RW - tx)
            rh = min(450, Y0 + RH - ty)
            s.sendall(struct.pack('>BBHHHH', 3, 0, tx, ty, rw, rh))
            tt = time.time()
            t = s.recv(1)
            while t[0] != 0:
                if t[0] == 1:
                    t = s.recv(1)
                    continue
                if t[0] == 2:
                    s.recv(3)
                    l = struct.unpack('>I', s.recv(4))[0]
                    s.recv(l)
                    t = s.recv(1)
                    continue
                raise IOError('unexpected msg %d' % t[0])
            s.recv(1)
            nr = struct.unpack('>H', s.recv(2))[0]
            for i in range(nr):
                hdr = b''
                while len(hdr) < 12:
                    d = s.recv(12 - len(hdr))
                    if not d:
                        raise IOError('closed waiting rect hdr')
                    hdr += d
                rx, ry, r2, c2 = struct.unpack('>HHHH', hdr[:8])
                enc = struct.unpack('>i', hdr[8:12])[0]
                need = r2 * c2 * 4  # 32bpp
                d = b''
                while len(d) < need:
                    c = s.recv(min(1 << 16, need - len(d)))
                    if not c:
                        raise IOError('closed mid-rect at %d/%d' % (len(d), need))
                    d += c
                if enc == 0:
                    im = Image.frombytes('RGB', (r2, c2), d, 'raw', 'BGRX')
                    img.paste(im, (rx - X0, ry - Y0))
                    got_any = True
                elif enc == -239:
                    pass  # cursor pseudo
                else:
                    P('skipped enc %d rect %dx%d' % (enc, r2, c2))
            P('tile (%d,%d) %dx%d done in %.1fs' % (tx, ty, rw, rh, time.time() - tt))
            img.save(OUT)
    if not got_any:
        raise IOError('no raw rect received')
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


