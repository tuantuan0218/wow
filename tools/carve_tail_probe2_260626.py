#!/usr/bin/env python3
# tail_probe2 — 密集区候选: 1MB预滤(零/错淘汰) → 450MB长解码 → 链式验证
import zlib, os, time
BASE=1048576
L=open(r'D:\tdsh\tail_probe2.log','w')
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True); L.write(time.strftime('%H:%M:%S')+' '+str(m)+'\n'); L.flush()
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
log('建 3.8G 解码器状态...')
dec=zlib.decompressobj(31)
with open(r'J:\AirBackup\260626.tar.gz.zk_partial_3p8G_old','rb') as f:
    while True:
        b=f.read(1<<23)
        if not b: break
        dec.decompress(b)
cands=[int(x) for x in open(r'D:\tdsh\tail_matches.txt').read().split() if int(x)<292_000_000]
log(f'密集区候选 {len(cands)}')
t0=time.time(); survivors=[]
for i,P in enumerate(cands):
    d2=dec.copy()
    try:
        b1=rd(P,256)
        o=d2.decompress(b1,1<<20)
    except zlib.error:
        continue
    if not o: continue
    if o[:65536].count(0)>0.95*65536: continue
    # 450MB 长解码
    fed=65536; out=o; alive=True
    try:
        while fed < 450_000_000:
            buf=rd(P+fed//4096,256)
            if len(buf)<256*4096: break
            oo=d2.decompress(buf); out+=oo; fed+=len(buf)
    except zlib.error:
        alive=False
    if alive and fed>=450_000_000:
        log(f'!! 长存活 lcn={P} fed={fed:,} out={len(out):,}')
        survivors.append((P,fed))
    if i%500==0: log(f'{i}/{len(cands)} t={time.time()-t0:.0f}s surv={len(survivors)}')
    if time.time()-t0>9000: log('超时'); break
log(f'完 survivors={survivors[:10]}')
os.close(dev)
