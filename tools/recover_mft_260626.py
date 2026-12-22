#!/usr/bin/env python3
# recover_mft_260626.py — 从 $MFT 原始镜像找已删的 260626.tar.gz (J: PhysicalDrive1)
# 用法: python recover_mft_260626.py <mft.bin> [关键词]
import struct, sys

fn = sys.argv[1] if len(sys.argv) > 1 else r"D:\tdsh\j_mft.bin"
kw = (sys.argv[2] if len(sys.argv) > 2 else "260626.tar.gz").encode("utf-16-le")
data = open(fn, "rb").read()
print(f"MFT size: {len(data)/1e9:.2f} GB, records: {len(data)//1024}")
hits = []
for i in range(0, len(data) - 1024, 1024):
    rec = data[i:i+1024]
    if rec[:4] != b"FILE": continue
    if kw not in rec: continue
    flags = struct.unpack("<H", rec[22:24])[0]  # 0x1=in_use, 0x2=dir
    inode = i // 1024
    # 找 $FILE_NAME 属性(0x30)里的名字和大小
    name = "?"; size = 0
    off = struct.unpack("<H", rec[20:22])[0]
    p = off
    while p + 4 <= 1024:
        atype = struct.unpack("<I", rec[p:p+4])[0]
        if atype == 0xFFFFFFFF: break
        alen = struct.unpack("<I", rec[p+4:p+8])[0]
        if alen == 0 or p + alen > 1024: break
        if atype == 0x30 and alen > 24:
            nlen = rec[p+24+64]
            noff = struct.unpack("<H", rec[p+24+20:p+24+22])[0]
            raw = rec[p+24+noff:p+24+noff+nlen*2]
            name = raw.decode("utf-16-le", "replace")
            rsz = struct.unpack("<Q", rec[p+24+56:p+24+64])[0] if alen > 80 else 0
            size = rsz
        p += alen
    hits.append((inode, flags, size, name))
    print(f"inode={inode} flags={flags:#x}({'在用' if flags&1 else '已删'}) size={size} name={name!r}")
print(f"共 {len(hits)} 条命中")
