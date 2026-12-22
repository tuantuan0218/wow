#!/usr/bin/env python3
# stitch7 — 已知明文雕刻: owner 放原始文件到 D:\tdsh\plaintext_wav\ 后运行
# 用 tar 明文流做逐字节验证, 重建整个 recover_260626.tar.gz
import zlib, os, time, hashlib, io, sys
SRC=r'D:\tdsh\plaintext_wav'      # 原始文件(按 tar 内相对路径放置)
OUT=r'D:\tdsh\recover_260626.tar.gz'
BASE=1048576
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True)
    open(r'D:\tdsh\recover7.log','a').write(time.strftime('%H:%M:%S')+' '+str(m)+'\n')
# 1. 构造期望明文流: 按已抢救 tar 前缀的 entry 顺序, 用本地同名文件内容替换
base=open(OUT,'rb').read()
dec=zlib.decompressobj(31); tar=dec.decompress(base)
# 列出基础 tar 的 entry 顺序与大小
entries=[]; p=0
while p+512<=len(tar):
    hdr=tar[p:p+512]
    if hdr==b'\0'*512: break
    name=hdr[:100].split(b'\0')[0].decode('utf8','replace')
    sz=int(hdr[124:136].split(b'\0')[0].strip() or b'0',8)
    entries.append((name,sz,p))
    p+=512+sz+((-sz)%512)
    if p+512>len(tar): break
log(f'基础 tar entries: {len(entries)}, 最后 {entries[-1][:2] if entries else None}')
# 明文池: 本地文件按 tar 名匹配
def local_plain(name, sz):
    rel=name.replace('260626一个人的宇宙/','')
    fp=os.path.join(SRC,rel)
    if os.path.exists(fp) and os.path.getsize(fp)==sz:
        return open(fp,'rb').read()
    return None

# 2. 构造期望明文流: entries 顺序串联 header+data(用明文) — 但 header 依赖 PAX, 直接用基础 tar 已解出的头部+明文 data
# 期望输出流 expect_stream: 从 tar 头部开始逐 entry: 512B 头(基础tar里已有)+data(明文)
expect_stream=bytearray()
for (name,sz,off) in entries:
    hdr=tar[off:off+512]
    data=tar[off+512:off+512+sz]  # 基础tar里的(可能是部分真数据)
    src=local_plain(name,sz)
    if src is not None: data=src
    expect_stream+=hdr+data+bytes((-sz)%512)
log(f'期望流 {len(expect_stream)}B (tar 全量)')
# 3. 拼接: dec 状态沿 base; 输出与 expect_stream 比对
out=open(OUT,'r+b'); out.seek(0); dec=zlib.decompressobj(31)
dec.decompress(out.read(len(base)))
written=len(base); verified=len(tar)
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
def ok_at(P):
    d2=dec.copy()
    try:
        o=d2.decompress(rd(P,64), 1<<20)
    except zlib.error: return None
    if len(o)==0: return None
    if expect_stream[verified:verified+len(o)]!=o: return None
    return d2
t0=time.time()
cur_p=None
while written<TARGET and time.time()-t0<6*3600:
    # 顺读: 从当前起点连续读+解码+写
    if cur_p is None:
        log('请先给出起点(由验证扫描得出)'); break
    # 本版: 由 --start 参数指定下一个验证点
    break
# 命令行: python stitch7 <start_lcn>
if len(sys.argv)>1:
    P=int(sys.argv[1])
    d2=ok_at(P)
    if d2 is None: log(f'起点 {P} 验证失败'); sys.exit(3)
    log(f'起点 {P} 验证通过, 顺读拼接')
    c=P; dec=d2
    while written<TARGET:
        buf=rd(c,256)
        try:
            o=dec.decompress(buf)
        except zlib.error:
            lo,hi=0,len(buf)
            while lo<hi:
                mid=(lo+hi)//2+1
                dd=dec.copy()
                try: dd.decompress(buf[:mid]); lo=mid
                except zlib.error: hi=mid-1
            valid=lo-1
            if valid>0:
                out.write(buf[:valid]); written+=valid
            log(f'stall @lcn={c}+{valid//4096} 已写 {written} ({100.0*written/TARGET:.1f}%)')
            break
        if len(o):
            if expect_stream[verified:verified+len(o)]!=o:
                log(f'!! 明文不匹配 @lcn={c} verified={verified}'); break
            verified+=len(o)
        out.write(buf); written+=len(buf); c+=256
    out.flush()
    hh=hashlib.sha256()
    with open(OUT,'rb') as f:
        for blk in iter(lambda:f.read(1<<22),b''): hh.update(blk)
    log(f'cum={written} sha256={hh.hexdigest()}')
log('退出')
