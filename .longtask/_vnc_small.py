import os, socket, struct, time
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
def rd(s,n,tmo=20):
    s.settimeout(tmo)
    d=b''
    while len(d)<n:
        try: c=s.recv(n-len(d))
        except socket.timeout: raise TimeoutError('timeout, got %d/%d'%(len(d),n))
        if not c: raise IOError('closed')
        d+=c
    return d
def fresh():
    s=socket.create_connection((HOST,5900),timeout=20)
    rd(s,12); s.sendall(b'RFB 003.008\n')
    n=rd(s,1)[0]; rd(s,n); s.sendall(b'\x02'); chal=rd(s,16)
    c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
    assert struct.unpack('>I',rd(s,4))[0]==0
    s.sendall(b'\x01'); si=rd(s,24)
    w,h=struct.unpack('>HH',si[:4])
    nlen=struct.unpack('>I',si[20:24])[0]; rd(s,nlen)
    return s,w,h
# 测试1: 小区域 raw 320x200
s,w,h=fresh()
s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',0))
x,y,rw,rh=200,200,320,200
s.sendall(struct.pack('>BBHHHH',3,0,x,y,rw,rh))
t0=time.time()
try:
    t=rd(s,1,25)
    P('msg',t[0],'%.1fs'%(time.time()-t0))
    if t[0]==0:
        rd(s,1); nr=struct.unpack('>H',rd(s,2))[0]; P('nrect',nr)
        for i in range(nr):
            hdr=rd(s,12); rx,ry,r2,c2=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
            P('rect',rx,ry,r2,c2,'enc',enc,'%.1fs'%(time.time()-t0))
            if enc==0: rd(s,r2*c2*4); P('got raw %d bytes OK'%((r2*c2*4)//4*4))
except Exception as e:
    P('SMALL RAW FAIL:', type(e).__name__, e)
s.close()
# 测试2: zlib 编码同区域
s,w,h=fresh()
s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',6))
s.sendall(struct.pack('>BBHHHH',3,0,x,y,rw,rh))
t0=time.time()
try:
    t=rd(s,1,25)
    P('msg',t[0],'%.1fs'%(time.time()-t0))
    if t[0]==0:
        rd(s,1); nr=struct.unpack('>H',rd(s,2))[0]; P('nrect',nr)
        for i in range(nr):
            hdr=rd(s,12); rx,ry,r2,c2=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
            P('rect',rx,ry,r2,c2,'enc',enc,'%.1fs'%(time.time()-t0))
            if enc==6:
                n=struct.unpack('>I',rd(s,4))[0]; d=zlib_d=rd(s,n); P('zlib bytes',n,'OK')
            elif enc==0:
                rd(s,r2*c2*4)
except Exception as e:
    P('ZLIB FAIL:', type(e).__name__, e)
s.close()
