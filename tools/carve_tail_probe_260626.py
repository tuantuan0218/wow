#!/usr/bin/env python3
# tail_probe — 有界尝试: 350M-600M 候选逐个长解码, 找"解得特别长"的真片段
import zlib, os, time
BASE=1048576
L=open(r'D:\tdsh\tail_probe.log','w')
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True); L.write(time.strftime('%H:%M:%S')+' '+str(m)+'\n'); L.flush()
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
log('建立 3.8G 解码器状态...')
dec=zlib.decompressobj(31)
with open(r'J:\AirBackup\260626.tar.gz.zk_partial_3p8G_old','rb') as f:
    while True:
        b=f.read(1<<23)
        if not b: break
        dec.decompress(b)
cands=[int(x) for x in open(r'D:\tdsh\tail_matches.txt').read().split() if 350_000_000 <= int(x) <= 976_754_000]
log(f'带内候选 {len(cands)}')
t0=time.time(); longs=[]
for i,P in enumerate(cands):
    d2=dec.copy(); fed=0
    try:
        while fed < 1<<30:  # 1GB cap
            buf=rd(P+fed//4096, 256)
            if len(buf)<256*4096: break
            d2.decompress(buf); fed+=len(buf)
    except zlib.error:
        pass
    if fed >= 50_000_000:
        log(f'长解码 lcn={P} len={fed:,}'); longs.append((P,fed))
    if i%200==0: log(f'{i}/{len(cands)} t={time.time()-t0:.0f}s longs={len(longs)}')
    if time.time()-t0>7200: log('超时'); break
log(f'完 longs={longs[:20]}')
