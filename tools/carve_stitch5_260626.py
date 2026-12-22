#!/usr/bin/env python3
import zlib, os, time, hashlib, sys
BM=open(r'D:\tdsh\j_bitmap.bin','rb').read(); N=976754384; BASE=1048576; TARGET=8572761508
OUT=r'D:\tdsh\recover_260626.tar.gz'
LO,HI=200_000_000,420_000_000
L=open(r'D:\tdsh\recover5.log','w')
def log(*a):
    print(time.strftime('%H:%M:%S'),*a,flush=True);L.write(time.strftime('%H:%M:%S')+' '+' '.join(map(str,a))+'\n');L.flush()
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0);return os.read(dev,n*4096)
# 基线解码器
out=open(OUT,'r+b'); out.seek(0); dec=zlib.decompressobj(31)
written=out.seek(0,2); out.seek(0)
dec.decompress(out.read(written))
log(f'基线 {written}B')
# ---- Phase1: 全带扫匹配点 ----
t0=time.time(); matches=[]
i=LO//8; endi=HI//8; cur=None
frs=[]
while i<endi:
    v=BM[i]
    if v!=0xFF:
        for bit in range(8):
            c=i*8+bit
            if c>=HI: break
            if not (v>>bit)&1:
                if cur is None: cur=c
            else:
                if cur is not None: frs.append((cur,c)); cur=None
    elif cur is not None: frs.append((cur,i*8)); cur=None
    i+=1
if cur is not None: frs.append((cur,HI))
log(f'空闲段 {len(frs)}')
for (s,e) in frs:
    if e-s<16: continue
    off=s
    while off<e-16:
        buf=rd(off,256)
        if len(buf)<256*4096: break
        for k in range(0,256,8):
            d2=dec.copy()
            try:
                o=d2.decompress(buf[k*4096:(k+8)*4096],1<<20)
                if len(o)>0:
                    matches.append(off+k)
                    if len(matches)%20==0: log(f'匹配#{len(matches)} lcn={off+k} t={time.time()-t0:.0f}s')
            except zlib.error: pass
        off+=2048
        if len(matches) and len(matches)%1==0 and time.time()-t0>5400: break
    if time.time()-t0>5400: log('Phase1超时'); break
log(f'Phase1完: {len(matches)} 匹配点 用时{time.time()-t0:.0f}s')
matches.sort()
open(r'D:\tdsh\matches.txt','w').write('\n'.join(map(str,matches)))
os.close(dev)
