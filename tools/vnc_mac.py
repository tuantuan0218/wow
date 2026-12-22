#!/usr/bin/env python3
# vnc_mac.py — 极简 RFB 客户端: 抓帧/点击/按键 (macOS Screen Sharing, VNC auth kl;')
import socket, struct, sys, time
HOST='192.168.1.12'; PW="kl;'"
def vnc_key(pw):
    pw=(pw+'\0'*8)[:8].encode('latin1'); k=bytearray(8)
    for i in range(8):
        r=0
        for j in range(8):
            if pw[i]&(1<<j): r|=1<<(7-j)
        k[i]=r
    return bytes(k)
def connect():
    from Crypto.Cipher import DES
    s=socket.create_connection((HOST,5900),timeout=20); s.settimeout(30)
    banner=s.recv(16); s.sendall(banner)
    resp=s.recv(64); n=resp[0]; types=[resp[1+i] for i in range(n)]
    idx=types.index(2); s.sendall(bytes([2]))
    chal=s.recv(16)
    c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
    r=s.recv(4); assert struct.unpack('>I',r)[0]==0, 'auth fail'
    s.sendall(b'\x01')  # ClientInit shared
    si=b''
    while len(si)<24: si+=s.recv(24-len(si))
    w,h=struct.unpack('>HH',si[:4])
    nlen=struct.unpack('>I',si[20:24])[0]
    nm=b''
    while len(nm)<nlen: nm+=s.recv(nlen-len(nm))
    # SetPixelFormat: raw, 32bpp
    s.sendall(struct.pack('>B',2))  # SetEncodings raw
    s.sendall(struct.pack('>BxH',3,1)+struct.pack('>i',0))
    return s,w,h
def fb(s,w,h):
    s.sendall(struct.pack('>BBH',3,0,0))  # FBUReq full
    while True:
        t=s.recv(4)
        if len(t)<4: continue
        msg=t[0]
        if msg==0:
            data=b''
            hdr=s.recv(24)
            nrect=struct.unpack('>H',hdr[2:4])[0]
            rects=[]
            need=16*nrect
            got=b''
            while len(got)<need: got+=s.recv(need-len(got))
            total=0; info=[]
            for i in range(nrect):
                x,y,rw,rh=struct.unpack('>HHHH',got[i*16:i*16+8])
                enc=struct.unpack('>i',got[i*16+8:i*16+12])[0]
                info.append((x,y,rw,rh,enc)); total+=rw*rh*4
            fb=bytearray(total); off=0
            t0=time.time()
            for (x,y,rw,rh,enc) in info:
                px=rw*rh*4; blk=bytearray()
                while len(blk)<px:
                    chunk=s.recv(min(1<<20, px-len(blk)))
                    if not chunk: raise IOError('closed')
                    blk+=chunk
                if time.time()-t0>2: print(f'下载中 {len(blk)}/{px}', flush=True)
                if off==0 and x==0 and y==0 and rw==w and rh==h: fb=blk
                else:
                    # 贴回 (按行)
                    for row in range(rh):
                        dst=((y+row)*w+x)*4
                        fb[dst:dst+rw*4]=blk[row*rw*4:(row+1)*rw*4]
            return fb
        else:
            # 吞掉其他消息
            if msg==1: s.recv(16)  # Bell? SetColourMapEntries 6+
            time.sleep(0.1)
def click(s,x,y,btn=1):
    s.sendall(struct.pack('>BBHHHBB',5,0,x,y,0,0,0))
    s.sendall(struct.pack('>BBHHHBB',5,0,x,y,btn,0,0))
    time.sleep(0.05)
    s.sendall(struct.pack('>BBHHHBB',5,0,x,y,0,0,0))
def key(s,code,down=True):
    s.sendall(struct.pack('>BB',4,1 if down else 0)+b'\0\0'+struct.pack('>H',code))
def save_png(fb,w,h,path):
    from PIL import Image
    img=Image.frombytes('RGB',(w,h),bytes(fb),'raw','BGRX')
    img.save(path)
    return path
if __name__=='__main__':
    s,w,h=connect()
    print(f'屏幕: {w}x{h}')
    fbm=fb(s,w,h)
    save_png(fbm,w,h,r'D:\tdsh\mac_screen.png')
    print('saved')
    s.close()
