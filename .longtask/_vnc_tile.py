import os, socket, struct, time, zlib
from Crypto.Cipher import DES
from PIL import Image
HOST='192.168.1.5'; _pwl=[l.strip() for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"_vnc_pw.txt"),encoding="utf8").read().splitlines()]; PW=([l.split('=',1)[1] for l in _pwl if l.startswith('vnc_pw=')]+[l for l in _pwl if l and not l.startswith('#')])[0]  # 密码仅存本地gitignore文件,不入库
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
assert struct.unpack('>I',rd(s,4))[0]==0, 'auth fail'
s.sendall(b'\x01'); si=rd(s,24)
W,H=struct.unpack('>HH',si[:4])
nlen=struct.unpack('>I',si[20:24])[0]; rd(s,nlen)
s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',6))  # zlib only, no cursor pseudo
img=Image.new('RGB',(W,H))
zo=zlib.decompressobj()
TW,TH=720,450
tiles=0; t0=time.time()
for ty in range(0,H,TH):
    for tx in range(0,W,TW):
        rw=min(TW,W-tx); rh=min(TH,H-ty)
        s.sendall(struct.pack('>BBHHHH',3,0,tx,ty,rw,rh))
        t=rd(s,1)
        while t[0]!=0:
            if t[0]==2: t=rd(s,1); continue  # Bell: 无负载
            if t[0]==1:
                b=rd(s,5)  # pad(1) + first-colour(2) + ncolours(2)，共5字节(RFC6143 §7.6.1)
                nc=struct.unpack('>H',b[3:5])[0]; rd(s,6*nc); t=rd(s,1); continue  # SetColourMapEntries: 5+6n
            if t[0]==3: rd(s,3); l=struct.unpack('>I',rd(s,4))[0]; rd(s,l); t=rd(s,1); continue  # ServerCutText
            else:
                nxt=b''.join(rd(s,1) for _ in range(8))
                raise SystemExit('unexpected msg type=%d next_bytes=%s (若反复出现,按RFC6143核对消息表)'%(t[0],nxt.hex()))
        rd(s,1); nr=struct.unpack('>H',rd(s,2))[0]
        for i in range(nr):
            hdr=rd(s,12); rx,ry,r2,c2=struct.unpack('>HHHH',hdr[:8]); enc=struct.unpack('>i',hdr[8:12])[0]
            if nr>1 or enc!=6: print('tile(%d,%d) rect%d enc=%d (%d,%d %dx%d)'%(tx,ty,i,enc,rx,ry,r2,c2), flush=True)
            if enc==6:
                zl=struct.unpack('>I',rd(s,4))[0]
                raw=rd(s,zl)
                if zo.eof: zo=zlib.decompressobj()
                try:
                    d=zo.decompress(raw)
                except zlib.error:
                    zo=zlib.decompressobj()
                    d=zo.decompress(raw)
                if len(d)!=r2*c2*4:
                    print('BAD tile@(%d,%d) got %d expect %d -> zo失位,断线重连'%(tx,ty,len(d),r2*c2*4), flush=True)
                    s.close(); raise SystemExit(2)  # 持久流兜底重建=失位,继续解必错位,宁可重来
                im=Image.frombytes('RGB',(r2,c2),d,'raw','BGRX'); img.paste(im,(rx,ry))
            elif enc==0:
                d=rd(s,r2*c2*4)
                im=Image.frombytes('RGB',(r2,c2),d,'raw','BGRX'); img.paste(im,(rx,ry))
            else:
                print('tile@(%d,%d) got enc %d rect(%d,%d %dx%d) skip'%(tx,ty,enc,rx,ry,r2,c2), flush=True)
                if enc==-239: rd(s,r2*c2*4); rd(s,((r2+7)//8)*c2)
        tiles+=1
        if tiles%16==0: print('progress %d tiles %.0fs'%(tiles,time.time()-t0), flush=True)
print('tiled %dx%d %d tiles in %.1fs'%(W,H,tiles,time.time()-t0), flush=True)
img.save('_air_screen_tiled.png')
print('SAVED _air_screen_tiled.png')
