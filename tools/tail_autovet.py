#!/usr/bin/env python3
# tail_autovet — 轮询 tail_probe2.log 新存活者, 自动 tar 头判定
import zlib, os, time, re
BASE=1048576
def log(m):
    open(r'D:\tdsh\autovet.log','a').write(time.strftime('%H:%M:%S')+' '+str(m)+'\n')
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
dec=zlib.decompressobj(31)
with open(r'J:\AirBackup\260626.tar.gz.zk_partial_3p8G_old','rb') as f:
    while True:
        b=f.read(1<<23)
        if not b: break
        dec.decompress(b)
seen=set(); done=set()
while True:
    try: s=open(r'D:\tdsh\tail_probe2.log',encoding='utf8',errors='replace').read()
    except: s=''
    hits=sorted(set(int(x) for x in re.findall(r'!! .*lcn=(\d+)',s)))
    for P in hits:
        if any(abs(P-d)<4096 for d in done): continue
        done.add(P)
        d2=dec.copy(); total=0; fed=0; hdrs=0; tail=b''
        try:
            while fed<1_800_000_000:
                buf=rd(P+fed//4096,256)
                if len(buf)<256*4096: break
                o=d2.decompress(buf); fed+=len(buf)
                if not o: continue
                total+=len(o); tail=(tail+o)[-1<<22:]
                abso=4888538400+total-len(tail)
                for i in range((-abso)%512,len(tail)-512,512):
                    h=tail[i:i+512]
                    if h[257:262] in (b'ustar',b'ustar '):
                        try: chk=int(h[148:156].split(b'\0')[0].strip() or b'0',8)
                        except: continue
                        if chk==sum(h[:148])+8*0x20+sum(h[156:512]):
                            log(f'!!! 合法TAR头 lcn={P} out={total:,} name={h[:40]!r}'); hdrs+=1
        except zlib.error as e:
            pass
        log(f'lcn={P} fed={fed:,} out={total:,} headers={hdrs} verdict={"HIT" if hdrs else "reject"}')
    time.sleep(120)
