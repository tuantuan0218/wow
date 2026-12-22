#!/usr/bin/env python3
# vnc_quick.py — 快速抓小区域帧 (zlib 编码) + click/key 接口
import socket, struct, sys, time, zlib
HOST='192.168.1.12'; PW="kl;'"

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
def connect(timeout=120):
    from Crypto.Cipher import DES
    s=socket.create_connection((HOST,5900),timeout=20); s.settimeout(timeout)
    banner=s.recv(16); s.sendall(banner)
    resp=s.recv(64); n=resp[0]; types=[resp[1+i] for i in range(n)]
    idx=types.index(2); s.sendall(bytes([2]))
    chal=s.recv(16)
    c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
    r=s.recv(4); assert struct.unpack('>I',r)[0]==0, 'auth fail'
    s.sendall(b'\x01')
    si=b''
    while len(si)<24: si+=s.recv(24-len(si))
    w,h=struct.unpack('>HH',si[:4])
    nlen=struct.unpack('>I',si[20:24])[0]
    nm=b''
    while nlen>0:
        c=s.recv(nlen)
        if not c: raise IOError('closed')
        nm+=c; nlen-=len(c)
    # SetEncodings: zlib(6) 或 raw(0)
    enc = 0 if globals().get('USE_RAW') else 6
    s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',enc))
    return s,w,h

def grab(s,w,h,x=0,y=0,rw=None,rh=None):
    rw=rw or w; rh=rh or h
    # FBU 请求 = 10 字节: type+incremental+x+y+w+h
    s.sendall(struct.pack('>BBHHHH',3,0,x,y,rw,rh))
    while True:
        t=rd(s,4)
        if t[0]!=0:
            continue  # 忽略其他消息类型
        nrect=struct.unpack('>H',t[2:4])[0]
        rects=rd(s,12*nrect)  # RFB rect 头是 12 字节, 不是 16!
        frames=[]
        for i in range(nrect):
            rx,ry,r2,c2=struct.unpack('>HHHH',rects[i*12:i*12+8])
            enc=struct.unpack('>i',rects[i*12+8:i*12+12])[0]
            if enc==6:
                ln=struct.unpack('>I',rd(s,4))[0]
                do=zlib.decompressobj()
                data=do.decompress(rd(s,ln))  # Apple zlib 流无终止标记, 部分解压即全量
                if len(data)<r2*c2*4: data=data.ljust(r2*c2*4,b'\x00')
            elif enc==0:
                data=rd(s,r2*c2*4)
            elif enc==-239:  # pseudo DesktopSize
                continue
            else:
                raise IOError(f'未处理 enc {enc}')
            frames.append((rx,ry,r2,c2,bytes(data)))
        if not frames: continue
        # 按 rect 并集建画布 (Apple 会把请求区域扩到瓦片边界)
        minx=min(f[0] for f in frames); miny=min(f[1] for f in frames)
        cw=max(f[0]+f[2] for f in frames)-minx
        ch=max(f[1]+f[3] for f in frames)-miny
        print(f'画布原点=({minx},{miny}) {cw}x{ch}')
        px=bytearray(cw*ch*4)
        for (rx,ry,r2,c2,data) in frames:
            for row in range(c2):
                dy=((ry-miny+row)*cw+(rx-minx))*4
                px[dy:dy+r2*4]=data[row*r2*4:(row+1)*r2*4]
        return px,cw,ch

def click(s,x,y,btn=1):
    # RFB PointerEvent = 6 字节: type+mask+x(U16)+y(U16)
    s.sendall(struct.pack('>BBHH',5,btn,x,y))
    time.sleep(0.06)
    s.sendall(struct.pack('>BBHH',5,0,x,y))

def key(s,code,down=True):
    # RFB KeyEvent = 8 字节: type+down-flag+pad(U16)+keysym(U32)
    s.sendall(struct.pack('>BBHI',4,1 if down else 0,0,code))

def type_str(s,text):
    M={'k':0x6B,'l':0x6C,';':0x3B,"'":0x27,'return':0xFF0D}
    for ch in text:
        c=M.get(ch)
        if c is None: raise IOError(f'no keycode for {ch!r}')
        key(s,c,True); time.sleep(0.05); key(s,c,False); time.sleep(0.1)

def save_png(fb,w,h,path):
    from PIL import Image
    img=Image.frombytes('RGB',(w,h),bytes(fb),'raw','BGRX')
    img.save(path); return path

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--act',default='grab',help='grab|click|type|enter')
    ap.add_argument('--raw',action='store_true',help='用raw编码避免Apple zlib流状态错位')
    ap.add_argument('--timeout',type=int,default=120)
    ap.add_argument('--out',default=r'D:\tdsh\mac_screen.png')
    ap.add_argument('--x',type=int,default=0); ap.add_argument('--y',type=int,default=0)
    ap.add_argument('--text',default='')
    ap.add_argument('--rw',type=int,default=0); ap.add_argument('--rh',type=int,default=0)
    a=ap.parse_args()
    globals()['USE_RAW']=a.raw
    s,w,h=connect(a.timeout)
    print(f'屏幕: {w}x{h}')
    if a.act=='grab':
        fb,gw,gh=grab(s,w,h,a.x,a.y,a.rw or None,a.rh or None)
        save_png(fb,gw,gh,a.out); print('saved',a.out,f'{gw}x{gh}')
    elif a.act=='click':
        click(s,a.x,a.y); print('clicked',a.x,a.y)
    elif a.act=='type':
        type_str(s,a.text); print('typed',repr(a.text))
        time.sleep(0.3); key(s,0xFF0D,True); key(s,0xFF0D,False); print('+enter')
    s.close()
