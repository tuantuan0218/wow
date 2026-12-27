# 8bpp full-frame grab from macOS VNC (RFB 003.008, DES auth) - READ ONLY
import socket, struct, time, sys, threading
from Crypto.Cipher import DES
from PIL import Image

HOST = '192.168.1.12'
PASSWORDS = open(__file__+".pw").read().split()  # 明文口令不入库: 同名 .pw 文件本地存放(gitignore)
OUT = '_air_8bpp.png'
DEADLINE = 290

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
    banner = s.recv(12)
    P('server banner:', banner)
    s.sendall(b'RFB 003.008\n')
    n = s.recv(1)[0]
    sec_types = s.recv(n)
    P('sec types:', list(sec_types))
    s.sendall(b'\x02')
    chal = b''
    while len(chal) < 16:
        c = s.recv(16 - len(chal))
        if not c:
            raise IOError('closed waiting challenge')
        chal += c
    ok = False
    for pw in PASSWORDS:
        c = DES.new(vnc_key(pw), DES.MODE_ECB)
        s.sendall(c.encrypt(chal))
        resp = s.recv(4)
        if struct.unpack('>I', resp)[0] == 0:
            P('auth OK with pw #%d' % (PASSWORDS.index(pw) + 1))
            ok = True
            break
        P('auth fail with pw #%d' % (PASSWORDS.index(pw) + 1))
    if not ok:
        raise IOError('all passwords failed')
    s.sendall(b'\x01')  # ClientInit: shared
    si = b''
    while len(si) < 24:
        d = s.recv(24 - len(si))
        if not d:
            raise IOError('closed waiting server init')
        si += d
    W, H = struct.unpack('>HH', si[:4])
    P('server resolution: %dx%d' % (W, H))
    nlen = struct.unpack('>I', si[20:24])[0]
    name = b''
    while len(name) < nlen:
        d = s.recv(nlen - len(name))
        if not d:
            raise IOError('closed waiting name')
        name += d
    P('server name:', name.decode('utf-8', 'replace'))

    # SetPixelFormat: 8bpp true-color, single byte per pixel
    # bits-per-pixel=8, depth=8, true-color-flag=1, red-max=7 (3b), green-max=7 (3b), blue-max=3 (2b)
    s.sendall(struct.pack('>BBBBHHHBBBxxx', 8, 8, 1, 0, 7, 7, 3, 0, 3, 0))
    P('sent SetPixelFormat 8bpp (3:3:2)')

    # SetEncodings: Raw only
    s.sendall(struct.pack('>BxH', 2, 1) + struct.pack('>i', 0))
    P('sent SetEncodings [Raw]')

    # FramebufferUpdateRequest full
    s.sendall(struct.pack('>BBHHHH', 3, 0, 0, 0, W, H))
    P('sent FullFBUReq %dx%d, streaming raw...' % (W, H))

    need = W * H  # 1 byte per pixel
    buf = bytearray()
    last_log = time.time()
    while len(buf) < need:
        if time.time() - t0 > DEADLINE:
            raise TimeoutError('deadline during pixel stream %d/%d KB' % (len(buf) // 1024, need // 1024))
        d = s.recv(min(1 << 16, need - len(buf)))
        if not d:
            raise IOError('closed mid-pixels at %d/%d KB' % (len(buf) // 1024, need // 1024))
        buf += d
        if time.time() - last_log > 15:
            P('... %d/%d KB (%.0f KB/s)' % (len(buf) // 1024, need // 1024, len(buf) / 1024 / (time.time() - t0)))
            last_log = time.time()
    P('pixel stream complete: %d bytes' % len(buf))

    # Map 8-bit value -> RGB using 3:3:2 expansion
    lut = bytearray(256 * 3)
    for v in range(256):
        r = (v >> 5) & 7
        g = (v >> 2) & 7
        b = v & 3
        lut[v * 3 + 0] = (r * 255) // 7
        lut[v * 3 + 1] = (g * 255) // 7
        lut[v * 3 + 2] = (b * 255) // 3
    raw = bytes(buf)
    expanded = bytes(lut[v * 3 + c] for v in raw for c in range(3))
    img = Image.frombytes('RGB', (W, H), expanded)
    img.save(OUT)
    P('SAVED %s (%d bytes on disk)' % (OUT, __import__('os').path.getsize(OUT)))
    result['err'] = None

th = threading.Thread(target=worker, daemon=True)
th.start()
th.join(DEADLINE + 20)
if result['err'] is not None:
    print('FAILED:', result['err'], flush=True)
    sys.exit(1)
print('OK', flush=True)
