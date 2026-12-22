#!/usr/bin/env python3
# phase1_tail — 以 zk_partial 3.8G 解码器状态全盘扫候选(尾部片段起点)
import zlib, os, time
BM=open(r'D:\tdsh\j_bitmap.bin','rb').read(); N=976754384; BASE=1048576
LO,HI=911_000_000,976_754_000
L=open(r'D:\tdsh\tail_matches.log','w')
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True); L.write(time.strftime('%H:%M:%S')+' '+str(m)+'\n'); L.flush()
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
log('加载 zk_partial 3.8G 建立解码器状态...')
dec=zlib.decompressobj(31)
with open(r'J:\AirBackup\260626.tar.gz.zk_partial_3p8G_old','rb') as f:
    while True:
        b=f.read(1<<23)
        if not b: break
        dec.decompress(b)
log('状态就绪')
# 空闲段
frs=[];cur=None
i=LO//8; endi=min(HI//8,N//8)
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
matches=[]; t0=time.time(); probes=0
MOUT=open(r'D:\tdsh\tail_matches2.txt','w')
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
                probes+=1
                if len(o)>0:
                    matches.append(off+k)
                    MOUT.write(f'{off+k}\n'); MOUT.flush()
            except zlib.error:
                probes+=1
        off+=2048
        if len(matches)%500==0 and matches:
            log(f'匹配#{len(matches)} lcn={off} t={time.time()-t0:.0f}s probes={probes}')
        if probes%50000<32: log(f'进度 lcn={off} probes={probes}')
        if time.time()-t0>9000: log('超时停'); break
    if time.time()-t0>9000: break
log(f'完: {len(matches)} 候选 probes={probes} t={time.time()-t0:.0f}s')
MOUT.close(); os.close(dev)
