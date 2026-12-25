#!/usr/bin/env python3
# vnc_ev.py — 用标准 RFB 10B 指针 / 8B 按键事件驱动 macOS 锁屏解锁
# 用法: python vnc_ev.py <unlock|click|x,y|type:text|enter>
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
    s=socket.create_connection((HOST,5900),timeout=20); s.settimeout(20)
    banner=s.recv(16); s.sendall(banner)
    resp=s.recv(64); n=resp[0]; types=[resp[1+i] for i in range(n)]
    idx=types.index(2); s.sendall(bytes([2]))
    chal=s.recv(16)
    c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
    r=s.recv(4); assert struct.unpack('>I',r)[0]==0, 'auth fail'
    s.sendall(b'\x01')  # ClientInit shared
    si=b''
    while len(si)<24: si+=s.recv(24-len(si))
    nlen=struct.unpack('>I',si[20:24])[0]
    while nlen>0:
        cc=s.recv(nlen)
        if not cc: raise IOError('closed')
        nlen-=len(cc)
    return s

def pointer(s,x,y,mask=0):
    # RFB PointerEvent: 6B: type+mask+x(U16)+y(U16)  (10B 版本会让 Apple 服务器读错流)
    s.sendall(struct.pack('>BBHH',5,mask,x,y))
    time.sleep(0.05)

def click(s,x,y):
    pointer(s,x,y,0); pointer(s,x,y,1); time.sleep(0.06); pointer(s,x,y,0)

def keyev(s,keysym,down):
    # RFB KeyEvent: 8B: type+down+pad2+keysym(4)
    s.sendall(struct.pack('>BBxxI',4,1 if down else 0,keysym))
    time.sleep(0.05)

KEYS={'k':0x6B,'l':0x6C,';':0x3B,"'":0x27,'return':0xFF0D}

def type_text(s,text):
    for ch in text:
        ks=KEYS[ch]
        keyev(s,ks,True); keyev(s,ks,False); time.sleep(0.07)

if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else 'unlock'
    s=connect()
    print('connected', flush=True)
    x,y=(1440,1445)
    if cmd=='unlock':
        click(s,x,y); print('clicked avatar', flush=True)
        time.sleep(1.5)
        type_text(s,"kl;'"); keyev(s,0xFF0D,True); keyev(s,0xFF0D,False)
        print('password+return sent', flush=True)
    elif cmd=='click':
        a,b=sys.argv[2].split(','); click(s,int(a),int(b)); print('clicked',a,b, flush=True)
    elif cmd=='say':
        type_text(s,sys.argv[2]); print('typed', repr(sys.argv[2]), flush=True)
    elif cmd=='enter':
        keyev(s,0xFF0D,True); keyev(s,0xFF0D,False); print('enter', flush=True)
    time.sleep(1)
    s.close()
    print('done', flush=True)
