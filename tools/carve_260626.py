#!/usr/bin/env python3
# carve_260626.py — 在 J: 空闲簇段起始探测被删的 260626.tar.gz (gzip 魔数 + tar 内容)
import struct, zlib, sys, os
bm = open(r'D:\tdsh\j_bitmap.bin','rb').read()
N = 976754384
# 空闲段
ranges=[]; i=0
cur=None
b = bm
# 快速逐字节(位运算) — 122MB python 循环太慢,按 8 字节批量
import itertools
free = bytearray(b)
# 构建 free range 列表: 逐位太慢 -> 按字节: 0xFF 跳过
start=None
pos=0
CH = N
# 用 int.from_bytes 大整数位扫描(快)
big = int.from_bytes(b,'little')
if big.bit_length() < CH: pass
# 逐段: 从 big 找 0 位串
LO, HI = 200_000_000, 420_000_000  # LCN 热区
ranges=[]
x = big >> LO
off = LO
while off < HI:
    # 找下一段 0 串
    tb = (~x) & ((1<<64)-1)
    # 逐 64 位窗口找含 0 的段
    break
# 简化: 纯 python 位扫太慢,改用逐字节
fb = bm
i = LO//8
end = HI//8
cur=None
while i < end:
    v = fb[i]
    if v != 0xFF:
        for bit in range(8):
            c = i*8+bit
            if c >= N: break
            if not (v>>bit)&1:
                if cur is None: cur=c
            else:
                if cur is not None:
                    ranges.append((cur,c)); cur=None
    i+=1
if cur is not None: ranges.append((cur,N))
print(f'热区空闲段: {len(ranges)}')
dev = os.open(r'\\.\PhysicalDrive1', os.O_RDONLY | getattr(os,'O_BINARY',0))
BASE = 1048576
found=[]
for s,e in ranges:
    if e-s < 16: continue
    os.lseek(dev, BASE + s*4096, 0)
    buf = os.read(dev, 65536)
    if buf[:3] == b'\x1f\x8b\x08':
        try:
            d = zlib.decompressobj(31).decompress(buf, 1024)
            ok = b'260626' in d
        except Exception:
            ok = False; d=b''
        print(f'GZIP@LCN {s} len={e-s} tar吻合={ok} head={d[:32]!r}')
        found.append((s,e))
        if ok: break
os.close(dev)
print('候选:', found[:5])
