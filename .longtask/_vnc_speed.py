import os, socket, struct, time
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
def rd(s,n,tmo=60):
    s.settimeout(tmo)
    d=b''
    while len(d)<n:
        try: c=s.recv(n-len(d))
        except socket.timeout: raise TimeoutError('timeout %d/%d'%(len(d),n))
        if not c: raise IOError('closed')
        d+=c
    return d
s=socket.create_connection((HOST,5900),timeout=20)
rd(s,12); s.sendall(b'RFB 003.008\n')
n=rd(s,1)[0]; rd(s,n); s.sendall(b'\x02'); chal=rd(s,16)
c=DES.new(vnc_key(PW), DES.MODE_ECB); s.sendall(c.encrypt(chal))
assert struct.unpack('>I',rd(s,4))[0]==0
s.sendall(b'\x01'); si=rd(s,24)
nlen=struct.unpack('>I',si[20:24])[0]; rd(s,nlen)
s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',0))
def grab(x,y,rw,rh):
    s.sendall(struct.pack('>BBHHHH',3,0,x,y,rw,rh))
    t0=time.time()
    t=rd(s,1)
    while t[0]!=0:
        if t[0]==1: t=rd(s,1); continue
        if t[0]==2: rd(s,3); l=struct.unpack('>I',rd(s,4))[0]; rd(s,l); t=rd(s,1); continue
        raise SystemExit('msg %d'%t[0])
    rd(s,1); nr=struct.unpack('>H',rd(s,2))[0]
    tot=0
    for i in range(nr):
        hdr=rd(s,12); rx,ry,r2,c2=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
        need=r2*c2*4 if enc==0 else 0
        if need:
            got=0
            while got<need:
                d=s.recv(min(65536,need-got))
                if not d: raise IOError('closed mid-payload')
                got+=len(d)
            tot+=got
    dt=time.time()-t0
    P('grab %dx%d: %d bytes in %.1fs = %.0f KB/s'%(rw,rh,tot,dt,tot/dt/1024))
    return dt
grab(200,200,524,204)   # 小段
grab(0,0,720,450)       # 大段
grab(200,200,524,204)   # 小段复查
s.close(); P('DONE')
