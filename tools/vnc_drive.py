#!/usr/bin/env python3
# vnc_drive — 单连接驱动: auth→FBU(多编码尝试)→存帧; 支持 click
import socket, struct, time, sys
from Crypto.Cipher import DES
def vnc_key(pw):
    pw=(pw+'\0'*8)[:8].encode('latin1'); k=bytearray(8)
    for i in range(8):
        r=0
        for j in range(8):
            if pw[i]&(1<<j): r|=1<<(7-j)
        k[i]=r
    return bytes(k)
class VNC:
    def __init__(self):
        s=socket.create_connection(('192.168.1.12',5900),timeout=25); s.settimeout(45)
        self.s=s
        banner=self.rd(16); s.sendall(banner); time.sleep(0.3)
        resp=s.recv(64); n=resp[0]; self.types=[resp[1+i] for i in range(n)]
        assert 2 in self.types, self.types
        s.sendall(bytes([self.types.index(2)]))
        chal=self.rd(16)
        c=DES.new(vnc_key("kl;'"), DES.MODE_ECB); s.sendall(c.encrypt(chal))
        r=self.rd(4); assert r==b'\0\0\0\0', r
        s.sendall(b'\x01')
        si=self.rd(24); self.w,self.h=struct.unpack('>HH',si[:4])
        nl=struct.unpack('>I',si[20:24])[0]; self.name=self.rd(nl)
        self.pf=si[4:20]
    def rd(self,n):
        d=b''
        while len(d)<n:
            c=self.s.recv(n-len(d))
            if not c: raise IOError('closed')
            d+=c
        return d
    def fb(self, enc=None):
        if enc is not None:
            self.s.sendall(struct.pack('>BxH',2,1)+struct.pack('>i',enc))
        self.s.sendall(struct.pack('>BBH',3,0,0))
        hdr=self.rd(4)
        assert hdr[0]==0, ('非FBU',hdr[:1].hex())
        nrect=struct.unpack('>H',hdr[2:4])[0]
        info=[]
        got=self.rd(16*nrect)
        for i in range(nrect):
            x,y,rw,rh=struct.unpack('>HHHH',got[i*16:i*16+8])
            e=struct.unpack('>i',got[i*16+8:i*16+12])[0]
            info.append((x,y,rw,rh,e))
        return info
if __name__=='__main__':
    v=VNC()
    print('屏幕:',v.w,v.h,'PF:',v.pf.hex())
    for enc in (None,0,5,16,-258):
        try:
            info=v.fb(enc)
            print(f'enc={enc}: rects={info[:3]}')
            break
        except Exception as e:
            print(f'enc={enc}: {e}'); v=VNC()
