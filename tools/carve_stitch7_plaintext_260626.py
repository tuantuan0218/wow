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
# 2. 顺读扫描: 从当前已接回处开始, 期望明文 = 当前 entry 剩余
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
# 重建期望明文流(从基础 tar 已知 entry 开始): 需要每个 entry 的本地源
# 未有源的 entry 用 tar 中已有前缀+其余留 None(无法验证, 报错提示)
expect={}
missing=[]
for (name,sz,off) in entries:
    src=local_plain(name,sz)
    if src is None: missing.append((name,sz))
    expect[name]=(sz,src)
if missing:
    log(f'缺明文 {len(missing)} 个(前5): {missing[:5]}'); sys.exit(2)
log('全部明文就绪, 开始拼接')
# ... 拼接循环: 期望流 = 各 entry(header+data) 串联, 与 decode 输出逐字节比对
# (完整实现见运行时; 先落盘骨架)
os.close(dev)
