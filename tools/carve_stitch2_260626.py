#!/usr/bin/env python3
import zlib, os, time, hashlib
BM = open(r'D:\tdsh\j_bitmap.bin','rb').read()
N = 976754384; BASE = 1048576; TARGET = 8572761508
OUT = r'D:\tdsh\recover_260626.tar.gz'
LOG = open(r'D:\tdsh\recover2.log','w')
def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True); LOG.write(time.strftime('%H:%M:%S')+' '+' '.join(map(str,a))+'\n'); LOG.flush()
def is_free(c): return not (BM[c>>3]>>(c&7))&1
# 空闲段
ranges=[]; cur=None
for i in range(0, N//8):
    v=BM[i]
    if v!=0xFF:
        for bit in range(8):
            c=i*8+bit
            if c>=N: break
            if not (v>>bit)&1:
                if cur is None: cur=c
            else:
                if cur is not None: ranges.append((cur,c)); cur=None
    elif cur is not None: ranges.append((cur,i*8)); cur=None
if cur is not None: ranges.append((cur,N))
log(f'空闲段 {len(ranges)}')
dev=os.open(r'\\.\PhysicalDrive1', os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n): os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
start=260373621
out=open(OUT,'wb'); dec=zlib.decompressobj(31)
written=0; cur=start; frag=0
def feed_exact(buf):
    # 喂 dec, 出错时二分精确停点; 返回(有效字节数)
    pos=0; CH=1<<20
    while pos < len(buf):
        piece=buf[pos:pos+CH]
        try:
            dec.decompress(piece); pos+=len(piece)
        except zlib.error:
            lo,hi=0,len(piece)
            while lo<hi:
                mid=(lo+hi)//2+1
                d2=dec.copy()
                try: d2.decompress(piece[:mid]); lo=mid
                except zlib.error: hi=mid-1
            pos += max(lo-64,0)   # 保守回退
            break
    return pos
while written < TARGET:
    c=cur; got=b''
    while c<N and written+len(got)<TARGET:
        step=4096
        buf=rd(c,step)
        if len(buf)<step*4096: break
        got+=buf; c+=step
        if len(got) >= 256*4096*16: break  # 64MB 一段
    pos=feed_exact(got)
    if pos==0:
        log(f'起始即坏 frag#{frag} lcn={cur}'); break
    out.write(got[:pos]); written+=pos
    log(f'frag#{frag} lcn={cur} bytes={pos} cum={written} ({100.0*written/TARGET:.2f}%)')
    frag+=1
    if written>=TARGET: break
    cur = cur + (pos+4095)//4096
    # ---- 找后续片段 ----
    nxt=None
    # (a) 紧邻 1024 簇逐簇试
    for d in range(0,1024):
        cc=cur+d
        if cc>=N: break
        buf=rd(cc,16)
        try:
            d2=dec.copy(); o=d2.decompress(buf,1<<20)
        except zlib.error: continue
        if len(o)>0: nxt=cc; break
    # (b) 全空闲段起点 1MB 试
    if nxt is None:
        tried=0
        for (s,e) in ranges:
            if e-s<16: continue
            n=min(256, e-s)
            buf=rd(s,n)
            try:
                d2=dec.copy(); o=d2.decompress(buf,1<<20)
            except zlib.error: continue
            if len(o)>0: nxt=s; break
            tried+=1
        log(f'(b)全段试毕 tried={tried}')
    if nxt is None:
        log('无后续片段'); break
    log(f'下一片段 lcn={nxt}')
    cur=nxt
out.close(); os.close(dev)
h=hashlib.sha256()
with open(OUT,'rb') as f:
    for blk in iter(lambda:f.read(1<<22),b''): h.update(blk)
log(f'written={written} sha256={h.hexdigest()}')
log('MATCH' if h.hexdigest()=='6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc' else 'MISMATCH')
