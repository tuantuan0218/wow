import os, socket, struct, time, sys
from Crypto.Cipher import DES
HOST='192.168.1.12'; PW=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"_vnc_pw.txt"),encoding="utf8").read().splitlines()[0].strip()  # 密码仅存本地gitignore文件,不入库
def P(*a): print(*a, flush=True)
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
banner=rd(s,12); P('banner',banner); s.sendall(b'RFB 003.008\n')
n=rd(s,1)[0]; types=rd(s,n); s.sendall(b'\x02'); chal=rd(s,16)
c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
res=struct.unpack('>I',rd(s,4))[0]; P('auth',res)
s.sendall(struct.pack('>B',1))
si=rd(s,24)
w,h=struct.unpack('>HH',si[:4])
P('ServerInit %dx%d'%(w,h), 'fmt', si[4:16].hex())
nlen=struct.unpack('>I',si[20:24])[0]; P('name', rd(s,nlen))
s.sendall(struct.pack('>BxH',2,2)+struct.pack('>ii',0,-239))  # raw + pseudo desktop size
s.sendall(struct.pack('>BBHHHH',3,0,0,0,w,h))
t0=time.time()
t=rd(s,1); P('first msg', t[0], '%.1fs'%(time.time()-t0))
if t[0]==0:
    rd(s,1); nrect=struct.unpack('>H',rd(s,2))[0]; P('nrect',nrect)
    tot=0
    for i in range(nrect):
        hdr=rd(s,12)
        rx,ry,rw,rh=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
        P('rect',rx,ry,rw,rh,'enc',enc)
        if enc==0: d=rd(s,rw*rh*4); tot+=rw*rh*4
        elif enc==-239: rd(s,8)
        else: P('unsupported enc'); break
    P('done total bytes', tot)
else:
    P('hex', t.hex())
