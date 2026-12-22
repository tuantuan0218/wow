#!/usr/bin/env python3
import zlib, os, time, hashlib
BM=open(r'D:\tdsh\j_bitmap.bin','rb').read(); N=976754384; BASE=1048576; TARGET=8572761508
OUT=r'D:\tdsh\recover_260626.tar.gz'
def is_free(c): return not (BM[c>>3]>>(c&7))&1
LO,HI=200_000_000,420_000_000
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
L=open(r'D:\tdsh\recover4.log','w')
def log(*a):
    print(time.strftime('%H:%M:%S'),*a,flush=True);L.write(time.strftime('%H:%M:%S')+' '+' '.join(map(str,a))+'\n');L.flush()
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0);return os.read(dev,n*4096)
out=open(OUT,'r+b'); out.seek(0,2); written=out.tell()
out.seek(0); dec=zlib.decompressobj(31); dec.decompress(out.read(written))
log(f'基线 {written}B 解码OK, 开始循环')
t0=time.time()
def feed_exact(buf):
    pos=0;CH=1<<20
    while pos<len(buf):
        piece=buf[pos:pos+CH]
        try: dec.decompress(piece); pos+=len(piece)
        except zlib.error:
            lo,hi=0,len(piece)
            while lo<hi:
                mid=(lo+hi)//2+1
                d2=dec.copy()
                try: d2.decompress(piece[:mid]); lo=mid
                except zlib.error: hi=mid-1
            pos+=max(lo-64,0); break
    return pos
def probe(cur):
    # 邻域优先(前后2M簇), 再全带 stride 8
    wins=[(max(0,cur-2_000_000),cur+2_000_000,8)]
    wins.append((LO,HI,8))
    for (a,b,st) in wins:
        for (s,e) in frs:
            if e<=a or s>=b or e-s<16: continue
            off=max(s,a)
            while off<min(e,b)-16:
                buf=rd(off,256)
                if len(buf)<256*4096: break
                for k in range(0,256,st):
                    d2=dec.copy()
                    try:
                        o=d2.decompress(buf[k*4096:(k+8)*4096],1<<20)
                        if len(o)>0: return off+k
                    except zlib.error: pass
                off+=2048
        log(f'窗口{a}-{b}无匹配')
    return None
while written<TARGET:
    # 顺读拼接(无视bitmap直到 stall)
    c=cur= None
    # 先确定当前应续的位置: 上次 stall 后已定位? 用 last 变量
    break
# 主循环
cur=None; stall_pos=None
while written<TARGET and time.time()-t0<10800:
    # 起始: 若无 cur, 先顺读基线末尾所在连续区
    if cur is None:
        # 从 260373621 起把连续可解流全部吃掉
        c=260373621
        while written<TARGET:
            buf=rd(c,4096)
            if len(buf)<4096*4096: buf=buf
            pos=feed_exact(buf)
            if pos>0:
                out.write(buf[:pos]); written+=pos; c+=pos//4096
                if pos<len(buf): break
            else: break
        log(f'顺读至 {written} lcn={c} ({100.0*written/TARGET:.2f}%)')
        cur=c
    m=probe(cur)
    if m is None:
        log('全带无匹配, 停止'); break
    log(f'匹配 lcn={m}')
    # 从 m 拼接
    c=m
    while written<TARGET:
        buf=rd(c,4096)
        pos=feed_exact(buf)
        if pos>0:
            out.write(buf[:pos]); written+=pos; c+=pos//4096
            if pos<len(buf): break
        else:
            c+=1  # 跳一簇重试? 不应发生
            break
    cur=c
    log(f'拼至 {written} ({100.0*written/TARGET:.2f}%)')
out.flush()
h=hashlib.sha256()
with open(OUT,'rb') as f:
    for blk in iter(lambda:f.read(1<<22),b''): h.update(blk)
log(f'written={written} sha256={h.hexdigest()}')
log('MATCH' if h.hexdigest()=='6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc' else 'MISMATCH')
