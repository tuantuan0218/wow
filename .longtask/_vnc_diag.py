import os, socket, struct, time, sys
from Crypto.Cipher import DES
HOST='192.168.1.12'; PW=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"_vnc_pw.txt"),encoding="utf8").read().splitlines()[0].strip()  # 密码仅存本地gitignore文件,不入库
def P(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def vnc_key(pw):
    pw=(pw+'\0'*8)[:8].encode('latin1'); k=bytearray(8)
    for i in range(8):
        r=0
        for j in range(8):
            if pw[i]&(1<<j): r|=1<<(7-j)
        k[i]=r
    return bytes(k)
def rd(s,n,tmo=20):
    s.settimeout(tmo)
    d=b''
    while len(d)<n:
        try: c=s.recv(n-len(d))
        except socket.timeout: raise TimeoutError('timeout %d/%d'%(len(d),n))
        if not c: raise IOError('closed')
        d+=c
    return d
P('connecting')
s=socket.create_connection((HOST,5900),timeout=20)
P('banner', rd(s,12))
s.sendall(b'RFB 003.008\n')
n=rd(s,1)[0]; types=rd(s,n); P('types',list(types))
s.sendall(b'\x02'); chal=rd(s,16)
c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
res=struct.unpack('>I',rd(s,4))[0]; P('auth',res)
s.sendall(b'\x01'); si=rd(s,24)
W,H=struct.unpack('>HH',si[:4]); P('size',W,H)
nlen=struct.unpack('>I',si[20:24])[0]; P('name', rd(s,nlen))
s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',0)); P('encodings set raw')
# 第一块 tile
s.sendall(struct.pack('>BBHHHH',3,0,0,0,720,450)); P('FBU req tile1')
t=rd(s,1,25); P('msg',t[0])
if t[0]==0:
    rd(s,1); nr=struct.unpack('>H',rd(s,2))[0]; P('nrect',nr)
    for i in range(nr):
        hdr=rd(s,12); rx,ry,r2,c2=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
        P('rect',rx,ry,r2,c2,enc)
        if enc==0: rd(s,r2*c2*4); P('payload ok')
# 第二块 tile
s.sendall(struct.pack('>BBHHHH',3,720,0,720,450)); P('FBU req tile2')
t=rd(s,1,25); P('msg',t[0])
if t[0]==0:
    rd(s,1); nr=struct.unpack('>H',rd(s,2))[0]; P('nrect',nr)
    for i in range(nr):
        hdr=rd(s,12); rx,ry,r2,c2=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
        P('rect',rx,ry,r2,c2,enc)
        if enc==0: rd(s,r2*c2*4); P('payload ok')
s.close(); P('DONE')
