#!/usr/bin/env python3
# vnc_probe.py — 探测 Apple VNC 帧格式: raw/zlib 小区域, 打印 rect 头与 body
import socket, struct, sys, time, zlib
from Crypto.Cipher import DES
HOST='192.168.1.12'; PW="kl;'"

def vnc_key(pw):
    pw=(pw+'\0'*8)[:8].encode('latin1'); k=bytearray(8)
    for i in range(8):
        r=0
        for j in range(8):
            if pw[i]&(1<<j): r|=1<<(7-j)
        k[i]=r
    return bytes(k)

def rd(s,n,tag=''):
    d=b''
    while len(d)<n:
        c=s.recv(n-len(d))
        if not c: raise IOError('closed@'+tag)
        d+=c
    return d

def connect():
    s=socket.create_connection((HOST,5900),timeout=20); s.settimeout(60)
    banner=rd(s,12,'banner'); s.sendall(banner)
    n=rd(s,1,'ntypes')[0]
    types=list(rd(s,n,'types'))
    s.sendall(bytes([2]))  # 发类型值 2 (VNC auth), 不是列表下标
    chal=rd(s,16,'chal')
    c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
    r=rd(s,4,'auth'); assert struct.unpack('>I',r)[0]==0,'auth fail'
    s.sendall(b'\x01')
    si=rd(s,24,'si'); w,h=struct.unpack('>HH',si[:4]); nlen=struct.unpack('>I',si[20:24])[0]
    if nlen: rd(s,nlen,'name')
    return s,w,h

def probe(enc,x,y,w,h):
    print(f'--- probe enc={enc} region {w}x{h}@({x},{y}) ---')
    s,sw,sh=connect()
    s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',enc))
    time.sleep(0.3)
    s.sendall(struct.pack('>BBHHHH',3,0,x,y,w,h))
    t=rd(s,4,'msg')
    while t[0]!=0:
        print(f'非FBU消息 type={t[0]} 再跳4字节')
        t=rd(s,4,'msg')
    nrect=struct.unpack('>H',t[2:4])[0]
    print(f'nrect={nrect}')
    for i in range(nrect):
        rh=rd(s,12,'rect')
        rx,ry,rw,rh_,e=struct.unpack('>HHHHi',rh)
        print(f'rect#{i}: x={rx} y={ry} w={rw} h={rh_} enc={e}')
        if e==0:
            need=rw*rh_*4
            if need>400000:
                print(f'  raw body {need}B 过大(服务器无视区域?) 放弃读取')
                s.close(); return
            body=rd(s,need,'raw')
            print(f'  raw body {len(body)}B 首8字节 {body[:8].hex()}')
        elif e==6:
            ln=struct.unpack('>I',rd(s,4,'zlen'))[0]
            print(f'  zlib len={ln}')
            body=rd(s,ln,'zbody')
            try:
                d=zlib.decompress(body)
                print(f'  OK zlib 全解 {len(d)}B')
            except Exception as ex:
                print(f'  zlib全解失败: {ex}')
                do=zlib.decompressobj()
                try:
                    out=do.decompress(body)
                    print(f'  部分解压 {len(out)}B (期望 {rw*rh_*4}B) 首字节 {out[:8].hex() if out else ""}')
                except Exception as ex2:
                    print(f'  部分解压也失败: {ex2}; body首16 {body[:16].hex()} 尾8 {body[-8:].hex()}')
        elif e==-239:
            print('  DesktopSize 伪矩形(无body)')
        else:
            print(f'  未处理编码 {e}')
    s.close()

if __name__=='__main__':
    print(f'探针启动')
    probe(0,100,100,64,64)
    probe(6,100,100,64,64)
    print('done')
