#!/usr/bin/env python3
# stitch6 — 用 tar 头强判据拼接: 候选须在恰好 R 字节后产出合法 tar header
import zlib, os, time, hashlib, struct
TARGET=8572761508; OUT=r'D:\tdsh\recover_260626.tar.gz'
BASE=1048576
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True)
    open(r'D:\tdsh\recover6.log','a').write(time.strftime('%H:%M:%S')+' '+m+'\n')
def valid_tar_hdr(b):
    if len(b)<512: return False
    if b[257:262] not in (b'ustar',b'ustar '): return False
    try: chk=int(b[148:156].split(b'\0')[0].strip() or b'0',8)
    except Exception: return False
    s=sum(b[:148])+8*0x20+sum(b[156:512])
    return chk==s
def parse_hdr(b):
    name=b[:100].split(b'\0')[0].decode('utf8','replace')
    try: size=int(b[124:136].split(b'\0')[0].strip() or b'0',8)
    except Exception: size=0
    pref=b[345:500].split(b'\0')[0].decode('utf8','replace')
    return (pref+'/'+name if pref and not name.startswith('/') else name), size
# Phase2: 增量读 matches.txt
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0);return os.read(dev,n*4096)
matches_seen=0; cand=[]
base=open(OUT,'rb').read()
# 解码基线 → tar 流状态
dec=zlib.decompressobj(31)
tar=dec.decompress(base)
log(f'基线 {len(base)}B -> tar {len(tar)}B')
# 走 tar 定位当前位置
p=0
while p+512<=len(tar):
    hdr=tar[p:p+512]
    if hdr==b'\0'*512:
        log(f'tar 结束于 {p} (基线内完整!)'); break
    name,size=parse_hdr(hdr)
    if p+512+size>len(tar):
        R=p+512+size-len(tar)   # 当前 entry 剩余
        log(f'当前entry {name!r} size={size} 剩余R={R}')
        break
    p+=512+size
else:
    log('基线 tar 对齐异常'); sys.exit(1)
cur_entry=name; rem=R
written=len(base)
matches_seen=len(base)
LIM=8*3600
t0=time.time()
while written<TARGET and time.time()-t0<LIM:
    # 读新匹配
    try:
        lines=open(r'D:\tdsh\matches.txt').read().split()
    except FileNotFoundError:
        time.sleep(30); continue
    new=[int(x) for x in lines[matches_seen:]]
    if not new:
        time.sleep(30); continue
    matches_seen=len(lines)
    cand.extend(new)
    log(f'候选累计 {len(cand)}')
    tried=0
    while cand and written<TARGET and time.time()-t0<LIM:
        P=cand.pop(0); tried+=1
        d2=dec.copy()
        got=b''; out_ok=False
        try:
            c=0
            while True:
                buf=rd(P+c//4096, 256)
                if not buf: break
                o=d2.decompress(buf, 1<<22)
                got+=o; c+=len(buf)
                if len(got)>=rem+512: break
                if c> 700_000_000: break
        except zlib.error:
            continue
        if len(got)>=rem+512 and valid_tar_hdr(got[rem:rem+512]):
            # 真片段! 写入 written 之后到 (written+?) — 精确字节: 我们不知道片段确切字节数
            # 解法: 该片段的输入字节数未知, 但 tar 输出对齐即可; 输入=从P起喂到产出 rem+512 的量
            nbytes=c
            # 回填: out 当前 written; 需把 P 片段的前 nbytes 字节写入
            out.seek(0,2)
            c2=0; acc=b''
            while c2<nbytes:
                blk=rd(P+c2//4096,256); acc+=blk; c2+=len(blk)
            out.write(acc[:nbytes])
            written+=nbytes
            dec=d2  # 推进状态
            tar2=got
            # 更新 entry 状态: rem 消耗完, 后续从 tar2[rem+512:] 继续走 entry
            rem2=len(got)-(rem+512)
            q=0
            while True:
                if rem2>=512:
                    hdr=tar2[rem+512+q:rem+512+q+512] if q==0 else None
                break
            # 简化: 重新整体计算 — 从 tar 头部重新走太贵; 改为跟踪:
            # 新状态 = 旧entry已满, 从 rem+512 起是新 hdr
            nh=tar2[rem:rem+512]
            if nh[:1]==b'\0':
                log('tar 终止块 — gz 应已接近尾部')
                rem=0; cur_entry='EOF'
            else:
                nm,sz=parse_hdr(nh)
                produced=len(got)-(rem+512)
                cur_entry=nm
                rem=sz-produced if sz>produced else 0
                log(f'片段锁定 lcn={P} in={nbytes} 新entry {nm!r} size={sz} 剩余{rem}')
            break
    log(f'本批 {tried} 候选试毕 written={written}')
if written>=TARGET:
    h=hashlib.sha256(open(OUT,'rb').read()).hexdigest() if os.path.getsize(OUT)<3*10**9 else None
    log(f'完成 {written}')
    if h is None:
        hh=hashlib.sha256()
        with open(OUT,'rb') as f:
            for blk in iter(lambda:f.read(1<<22),b''): hh.update(blk)
        h=hh.hexdigest()
    log(f'sha256={h}')
    log('MATCH' if h=='6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc' else 'MISMATCH')
