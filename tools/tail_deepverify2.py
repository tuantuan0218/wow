#!/usr/bin/env python3
import zlib, os, time
BASE=1048576
L=open(r'D:\tdsh\deepverify.log','w')
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True); L.write(time.strftime('%H:%M:%S')+' '+str(m)+'\n'); L.flush()
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
dec=zlib.decompressobj(31)
with open(r'J:\AirBackup\260626.tar.gz.zk_partial_3p8G_old','rb') as f:
    while True:
        b=f.read(1<<23)
        if not b: break
        dec.decompress(b)
for P in (252721644, 252737916, 252739908, 252762508):
    d2=dec.copy()
    total_out=0; fed=0; hdrs=0; tail=b''; t0=time.time()
    try:
        while fed < 1_800_000_000:
            buf=rd(P+fed//4096,256)
            if len(buf)<256*4096: break
            o=d2.decompress(buf); fed+=len(buf)
            if not o: continue
            total_out+=len(o)
            tail=(tail+o)[-1<<22:]
            for i in range((-len(tail))%512, len(tail)-512, 512):
                h=tail[i:i+512]
                if h[257:262] in (b'ustar',b'ustar '):
                    try: chk=int(h[148:156].split(b'\0')[0].strip() or b'0',8)
                    except: continue
                    if chk==sum(h[:148])+8*0x20+sum(h[156:512]):
                        nm=h[:100].split(b'\0')[0]
                        sz=int(h[124:136].split(b'\0')[0].strip() or b'0',8)
                        log(f'lcn={P} TAR头 out@{total_out-(len(tail)-i):,}: {nm[:70]!r} sz={sz:,}'); hdrs+=1
    except zlib.error as e:
        log(f'lcn={P} zlib err fed={fed:,} out={total_out:,}: {e}')
    log(f'lcn={P} 汇总: fed={fed:,} out={total_out:,} headers={hdrs} t={time.time()-t0:.0f}s')
os.close(dev)
