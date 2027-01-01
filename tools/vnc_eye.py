#!/usr/bin/env python3
# vnc_eye.py — Air(192.168.1.5) 眼工具 v2
# 根因(2026-12-28 05:0x 定位)：读全 ServerInit(name) 后再发 SetPixelFormat → 服务端立即断连
# (macOS 26.2 新服务端行为)。绕过：跳过 SetPixelFormat，用 ServerInit 默认格式(32bpp
# 大端 RGBA) + raw 编码；ServerInit 的 name 字节留在缓冲区当作"伪 ServerCutText"处理。
# 用法: python tools/vnc_eye.py x y w h out.png
import socket, struct, sys, time, importlib.util, os
spec = importlib.util.spec_from_file_location("vnc_air", "tools/vnc_air.py")
va = importlib.util.module_from_spec(spec); spec.loader.exec_module(va)

HOST = os.environ.get('AIR_HOST', '192.168.1.5'); PORT = 5900; TIMEOUT = 60

def connect():
    from Crypto.Cipher import DES
    sock = socket.create_connection((HOST, PORT), timeout=TIMEOUT); sock.settimeout(TIMEOUT)
    va._rd(sock, 12)
    sock.sendall(b'RFB 003.008\n')
    n = va._rd(sock,1)[0]; va._rd(sock,n)
    sock.sendall(b'\x02')
    chal = va._rd(sock,16)
    c = DES.new(va._vnc_des_key(va._load_pw()), DES.MODE_ECB)
    sock.sendall(c.encrypt(chal))
    sec = struct.unpack('>I', va._rd(sock,4))[0]
    if sec: raise IOError('auth failed')
    sock.sendall(b'\x01')
    si = va._rd(sock,24)
    w,h = struct.unpack('>HH', si[:4])
    nl = struct.unpack('>I', si[20:24])[0]
    name = va._rd(sock,nl) if nl else b''
    print(f'[eye] auth ok, screen {w}x{h} (ServerInit 默认格式: 32bpp 大端)', flush=True)
    return sock, w, h

def grab(sock, x, y, w, h):
    """raw 编码分块抓取。跳过 SetPixelFormat。"""
    sock.sendall(struct.pack('>BxH', 2, 1) + struct.pack('>i', 0))  # raw
    CW, CH, PSIZE = 480, 360, 4
    from PIL import Image
    img = Image.new('RGB', (w, h))
    cy = y
    while cy < y + h:
        cx = x
        ch = min(CH, y + h - cy)
        while cx < x + w:
            cw = min(CW, x + w - cx)
            t0 = time.time()
            sock.sendall(struct.pack('>BBHHHH', 3, 0, cx, cy, cw, ch))
            got = 0; rects = []
            while got < 1:
                hdr = va._rd(sock, 4, 'fbu-hdr')
                if hdr[0] != 0: raise IOError(f'msg type {hdr[0]}')
                nrect = struct.unpack('>H', hdr[2:4])[0]
                for _ in range(nrect):
                    r = va._rd(sock, 12)
                    rx, ry, rw, rh = struct.unpack('>HHHH', r[:8])
                    enc = struct.unpack('>i', r[8:12])[0]
                    if enc != 0: raise IOError(f'enc={enc}')
                    px = va._rd(sock, rw*rh*PSIZE)
                    if (rx, ry, rw, rh) == (cx, cy, cw, ch):
                        im2 = Image.frombytes('RGBA', (cw, ch), px).convert('RGB')
                        img.paste(im2, (cx-x, cy-y))
                        got = 1
            print(f'  ({cx},{cy}) {cw}x{ch} {time.time()-t0:.1f}s', flush=True)
            cx += cw
        cy += ch
    return img

if __name__ == '__main__':
    x, y, w, h = map(int, sys.argv[1:5]); out = sys.argv[5]
    sock, sw, sh = connect()
    try:
        t0 = time.time()
        grab(sock, x, y, w, h).save(out)
        print(f'[eye] saved {out} {w}x{h} in {time.time()-t0:.1f}s')
    finally:
        sock.close()
