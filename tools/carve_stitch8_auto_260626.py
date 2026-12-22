#!/usr/bin/env python3
# stitch8 — 全自动已知明文重建: 明文文件放 D:\tdsh\plaintext_wav\<tar相对路径> 后运行
import zlib, os, time, hashlib, sys
SRC=r'D:\tdsh\plaintext_wav'; OUT=r'D:\tdsh\recover_260626.tar.gz'; BASE=1048576
TARGET=8572761508
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True)
    open(r'D:\tdsh\recover8.log','a').write(time.strftime('%H:%M:%S')+' '+str(m)+'\n')
base=open(OUT,'rb').read()
dec0=zlib.decompressobj(31); tar=dec0.decompress(base)
entries=[]; p=0
while p+512<=len(tar):
    hdr=tar[p:p+512]
    if hdr==b'\0'*512: break
    name=hdr[:100].split(b'\0')[0].decode('utf8','replace')
    sz=int(hdr[124:136].split(b'\0')[0].strip() or b'0',8)
    entries.append((name,sz,off:=p))
    p+=512+sz+((-sz)%512)
    if p+512>len(tar): break
# 期望流
expect=bytearray(); missing=[]
for (name,sz,off) in entries:
    hdr=tar[off:off+512]
    rel=name.replace('260626一个人的宇宙/','')
    fp=os.path.join(SRC,rel)
    data=tar[off+512:off+512+sz]
    if os.path.exists(fp) and os.path.getsize(fp)==sz: data=open(fp,'rb').read()
    elif sz>0: missing.append((name,sz))
    expect+=hdr+data+bytes((-sz)%512)
if missing:
    log(f'缺明文 {len(missing)}: {missing[:8]}'); sys.exit(2)
log(f'期望流 {len(expect)}B 全明文就绪')
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
out=open(OUT,'r+b'); out.seek(0); dec=zlib.decompressobj(31)
dec.decompress(out.read(len(base)))
written=len(base); verified=len(tar)
cands=[int(x) for x in open(r'D:\tdsh\matches.txt').read().split()]
log(f'候选 {len(cands)}')
t0=time.time()
def try_cand(P):
    d2=dec.copy()
    try: o=d2.decompress(rd(P,64),1<<20)
    except zlib.error: return None
    if len(o)==0: return None
    if expect[verified:verified+len(o)]!=o: return None
    return d2
cur=None; used=set()
while written<TARGET and time.time()-t0<6*3600:
    if cur is None:
        found=None
        for i,P in enumerate(cands):
            if P in used: continue
            d2=try_cand(P)
            if d2 is not None:
                found=(i,P,d2); break
        if not found:
            log('候选耗尽仍缺段'); break
        i,P,d2=found
        log(f'片段起点 lcn={P}')
        cur=P; dec=d2
    else:
        c=cur
        while written<TARGET:
            buf=rd(c,256)
            try: o=dec.decompress(buf)
            except zlib.error:
                lo,hi=0,len(buf)
                while lo<hi:
                    mid=(lo+hi)//2+1
                    dd=dec.copy()
                    try: dd.decompress(buf[:mid]); lo=mid
                    except zlib.error: hi=mid-1
                v=lo-1
                if v>0:
                    out.write(buf[:v]); written+=v
                    o=dec.copy().decompress(buf[:v])
                log(f'stall @lcn={c}+{v//4096} cum={written} ({100.0*written/TARGET:.1f}%)')
                break
            if len(o):
                if expect[verified:verified+len(o)]!=o:
                    log(f'明文不符 @lcn={c} — 回退'); break
                verified+=len(o)
            out.write(buf); written+=len(buf); c+=256
        cur=None
out.flush()
hh=hashlib.sha256()
with open(OUT,'rb') as f:
    for blk in iter(lambda:f.read(1<<22),b''): hh.update(blk)
log(f'written={written} sha256={hh.hexdigest()}')
log('MATCH' if hh.hexdigest()=='6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc' else 'MISMATCH')
