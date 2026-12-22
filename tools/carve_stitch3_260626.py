#!/usr/bin/env python3
import zlib, os, time, hashlib
BM=open(r'D:\tdsh\j_bitmap.bin','rb').read(); N=976754384; BASE=1048576; TARGET=8572761508
OUT=r'D:\tdsh\recover_260626.tar.gz'; PREF=118489088
def is_free(c): return not (BM[c>>3]>>(c&7))&1
LO,HI=240_000_000,300_000_000
frs=[];cur=None
for i in range(LO//8,HI//8):
    v=BM[i]
    if v!=0xFF:
        for bit in range(8):
            c=i*8+bit
            if c>=N:break
            if not (v>>bit)&1:
                if cur is None:cur=c
            else:
                if cur is not None:frs.append((cur,c));cur=None
    elif cur is not None:frs.append((cur,i*8));cur=None
if cur is not None:frs.append((cur,N))
tot=sum(e-s for s,e in frs)
L=open(r'D:\tdsh\recover3.log','w')
def log(*a):
    print(time.strftime('%H:%M:%S'),*a,flush=True);L.write(time.strftime('%H:%M:%S')+' '+' '.join(map(str,a))+'\n');L.flush()
log(f'热区 {LO}-{HI} 空闲段 {len(frs)} 空闲簇 {tot:,}')
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0);return os.read(dev,n*4096)
dec=zlib.decompressobj(31)
base=open(OUT,'rb').read(PREF)
dec.decompress(base)
log('基线解码 OK')
probes=0; t0=time.time(); found=[]
for (s,e) in frs:
    if e-s<16: continue
    off=s
    while off<e-16:
        buf=rd(off,256)  # 1MB
        if len(buf)<256*4096: break
        for k in range(0,256,8):
            d2=dec.copy()
            try:
                o=d2.decompress(buf[k*4096:(k+8)*4096],1<<20)
                probes+=1
                if len(o)>0:
                    log(f'MATCH lcn={off+k} probe#{probes}')
                    found.append(off+k)
                    raise SystemExit if False else None
            except zlib.error:
                probes+=1
        off+=256*4096
        if probes%20000==0:
            log(f'probe#{probes} lcn={off} {time.time()-t0:.0f}s found={found}')
        if time.time()-t0>7200: log('超时停'); break
    if found or time.time()-t0>7200: break
log(f'结束 probes={probes} found={found} 用时{time.time()-t0:.0f}s')
os.close(dev)
