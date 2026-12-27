#!/usr/bin/env python3
# _vnc_grab2.py — 裸 RFB 抓全屏(raw+raw)，绕开 vncdotool 编码坑
import os, socket, struct, sys, zlib
HOST='192.168.1.12'; PW=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"_vnc_pw.txt"),encoding="utf8").read().splitlines()[0].strip()  # 密码仅存本地gitignore文件,不入库
def vnc_key(pw):
    pw=(pw+'\0'*8)[:8].encode('latin1'); k=bytearray(8)
    for i in range(8):
        r=0
        for j in range(8):
            if pw[i]&(1<<j): r|=1<<(7-j)
        k[i]=r
    return bytes(k)
def rd(s,n):
    d=b''
    while len(d)<n:
        c=s.recv(n-len(d))
        if not c: raise IOError('closed')
        d+=c
    return d
s=socket.create_connection((HOST,5900),timeout=20); s.settimeout(60)
banner=rd(s,12); print('banner',banner)
s.sendall(banner[:11]+b'\x00') if False else None
# respond with RFB 003.008
s.sendall(b'RFB 003.008\n')
n=rd(s,1)[0]; types=rd(s,n)
assert 2 in types, types
s.sendall(b'\x02')
chal=rd(s,16)
from Crypto.Cipher import DES
c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
sec=struct.unpack('>I',rd(s,4))[0]; assert sec==0, ('auth',sec)
s.sendall(b'\x01')  # share
si=rd(s,24)
w,h=struct.unpack('>HH',si[:4]); pf,=struct.unpack('>H',si[16:18]) if False else (None,)
print('server %dx%d name_len=%d'%(w,h,struct.unpack('>I',si[20:24])[0]))
nlen=struct.unpack('>I',si[20:24])[0]; nm=rd(s,nlen) if nlen else b''
print('name',nm)
# SetPixelFormat: 32bpp little-endian raw-friendly
pf=struct.pack('>BBBBHHHBBBxxxx',2,0,0,1,32,255,255,255,16,8)
s.sendall(struct.pack('>Bxxx',0)+pf)
# SetEncodings: raw only
s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',0))
# SetDesktopSize n/a; request full FBU non-incremental
s.sendall(struct.pack('>BBHHHH',3,0,0,0,w,h))
img=bytearray(w*h*4); got=0; rects=[]
t0=__import__('time').time()
while got < w*h*4:
    t=rd(s,1)
    if t[0]!=0:
        if t[0]==1: # Bell
            continue
        if t[0]==2: # ServerCutText
            rd(s,3); l=struct.unpack('>I',rd(s,4))[0]; rd(s,l); continue
        raise SystemExit('unexpected msg %d'%t[0])
    rd(s,1); nrect=struct.unpack('>H',rd(s,2))[0]
    for i in range(nrect):
        rx,ry,rw,rh=struct.unpack('>HHHH',rd(s,8))
        enc=struct.unpack('>i',rd(s,4))[0]
        assert enc==0, ('enc',enc)
        data=rd(s,rw*rh*4)
        # copy rows into img
        for r in range(rh):
            off=((ry+r)*w+rx)*4
            img[off:off+rw*4]=data[r*rw*4:(r+1)*rw*4]
        got+=rw*rh*4
print('frame done in %.1fs'%(__import__('time').time()-t0))
from PIL import Image
# VNC raw 32bpp is BGRA (little-endian) per our pixel format; PIL wants RGBA
im=Image.frombytes('RGBA',(w,h),bytes(img),'raw','BGRA')
im.save('_air_vnc_now.png')
print('SAVED _air_vnc_now.png %dx%d'%(w,h))
