#!/usr/bin/env python3
# carve_stitch_260626.py — 沿空闲簇重建被删的 260626.tar.gz, sha256 验收
import struct, zlib, os, sys, time, hashlib
BM = open(r'D:\tdsh\j_bitmap.bin','rb').read()
N = 976754384
BASE = 1048576
TARGET = 8572761508
OUT = r'D:\tdsh\recover_260626.tar.gz'
LOG = open(r'D:\tdsh\recover_260626.log','w')
def log(*a):
    print(time.strftime('%H:%M:%S'), *a); LOG.write(' '.join(map(str,a))+'\n'); LOG.flush()

# 全盘空闲段
ranges=[]; cur=None
for i in range(0, N//8):
    v = BM[i]
    if v != 0xFF:
        for bit in range(8):
            c = i*8+bit
            if c>=N: break
            if not (v>>bit)&1:
                if cur is None: cur=c
            else:
                if cur is not None:
                    ranges.append((cur,c)); cur=None
    elif cur is not None:
        ranges.append((cur, i*8)); cur=None
if cur is not None: ranges.append((cur,N))
log(f'空闲段 {len(ranges)} 条')
dev = os.open(r'\\.\PhysicalDrive1', os.O_RDONLY | getattr(os,'O_BINARY',0))
def rd(cl, nclusters):
    os.lseek(dev, BASE+cl*4096, 0)
    return os.read(dev, nclusters*4096)

def is_free(c): return not (BM[c>>3]>>(c&7))&1
start = 260373621
out = open(OUT,'wb')
dec = zlib.decompressobj(31)
written = 0; cur = start; frag=0
t0=time.time()
while written < TARGET:
    # 顺读当前连续空闲块
    chunk_clusters = 4096
    got = b''
    c = cur
    while c < N and is_free(c) and written+len(got) < TARGET:
        step = min(chunk_clusters, TARGET-written-len(got)//4096*1)
        step = min(step, 4096)
        buf = rd(c, step)
        if len(buf) < step*4096: break
        got += buf; c += step
    # 找到本段 stall 点: 逐块喂 zlib
    ok_len = 0
    pos_in = 0
    CH = 1<<20
    while pos_in < len(got):
        piece = got[pos_in:pos_in+CH]
        try:
            dec.decompress(piece)
            pos_in += len(piece)
        except zlib.error:
            # 二分找错误点
            lo, hi = 0, len(piece)
            while lo < hi:
                mid = (lo+hi)//2 + 1
                d2 = dec.copy()
                try:
                    d2.decompress(piece[:mid]); d2.flush()
                    lo = mid
                except zlib.error:
                    hi = mid-1
            pos_in += max(lo-1, 0)
            break
    if pos_in == 0:
        log(f'片段起点即坏 frag#{frag} lcn={cur}'); break
    out.write(got[:pos_in]); written += pos_in
    log(f'frag#{frag} lcn={cur} clusters={pos_in//4096} bytes={pos_in} cum={written} ({100.0*written/TARGET:.1f}%)')
    frag += 1
    if written >= TARGET: break
    cur = cur + (pos_in+4095)//4096
    # 探测下一段: 先试紧邻,再按 LCN 升序试空闲段起点
    cand_start = cur
    tried = 0; nxt=None
    for (s,e) in ranges:
        if e <= cur or e-s < 16: continue
        buf = rd(s, 16)
        d2 = dec.copy()
        try:
            o = d2.decompress(buf, 1<<20)
        except zlib.error:
            continue
        if len(o) > 0:
            nxt = s; break
        tried += 1
        if tried > 3000: break
    if nxt is None:
        log('找不到后续片段, 停止'); break
    cur = nxt
out.close()
os.close(dev)
h = hashlib.sha256()
with open(OUT,'rb') as f:
    for blk in iter(lambda: f.read(1<<22), b''): h.update(blk)
log(f'完成 written={written} sha256={h.hexdigest()}')
log('验收基线 sha256=6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc')
log('MATCH' if h.hexdigest()=='6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc' else 'MISMATCH')
