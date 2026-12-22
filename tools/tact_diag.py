#!/usr/bin/env python3
# tact_diag.py — 诊断 CKey→EKey 映射覆盖与可取性
import struct, zlib, hashlib, urllib.request, urllib.error

BASE = "http://blzdist-phx.necdn.leihuo.netease.com"
PROD = "tpr/bnt002"

m = open("/tmp/inst_manifest.bin","rb").read()
enc = open("/tmp/encoding.bin","rb").read()

anchor = m.find(b"Battle.net Launcher.exe")
off = anchor - 20
entries = []
while off + 21 <= len(m):
    ckey = m[off:off+16]
    size = struct.unpack(">I", m[off+16:off+20])[0]
    end = m.find(b"\x00", off+20)
    if end < 0: break
    name = m[off+20:end].decode("utf-8","replace")
    if not name or len(name) > 500: break
    entries.append((ckey,size,name))
    off = end+1
print(f"total entries: {len(entries)}")
mac = [(c,s,n) for c,s,n in entries if n.startswith("Battle.net.app/")]
print(f"mac entries: {len(mac)}")

# encoding 结构粗看
print("enc head:", enc[:21])
found = 0
for c,s,n in mac:
    hits = []
    st = 0
    while True:
        i = enc.find(c, st)
        if i < 0: break
        if i+32 <= len(enc): hits.append(enc[i+16:i+32].hex())
        st = i+1
    if hits: found += 1
    if len(mac) - found < 6 or found <= 3:
        print(f"  {n[-50:]}: hits={len(hits)} {hits[:3]}")
print(f"encoding 覆盖: {found}/{len(mac)}")

# encoding 里到底有多少对 (前16B,后16B) 对齐条目
pairs = 0
i = 0
# 试对齐扫描: 假设 headerA 从某偏移开始, 条目 32B 对齐
print("enc[21:64]:", enc[21:64])
