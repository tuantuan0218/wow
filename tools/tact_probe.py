#!/usr/bin/env python3
# tact_probe2.py — BLTE 修正版，探 manifest/encoding 结构
import urllib.request, struct, zlib, re

BASE = "http://blzdist-phx.necdn.leihuo.netease.com"
PATH = "tpr/bnt002"

def fetch(h, kind="data", base=PATH):
    p = f"{base}/{kind}/{h[0:2]}/{h[2:4]}/{h}"
    return urllib.request.urlopen(f"{BASE}/{p}", timeout=30).read()

def blte(d):
    assert d[:4] == b"BLTE", f"magic {d[:4]!r}"
    hdr = struct.unpack(">I", d[4:8])[0]
    if hdr == 0:
        t, payload = d[8:9], d[9:]
        if t == b"N": return payload
        if t == b"Z": return zlib.decompress(payload)
        raise Exception(f"single type {t!r}")
    n = (hdr - 12) // 24
    out = b""
    off = hdr
    for i in range(n):
        csz = struct.unpack(">I", d[12+i*24:16+i*24])[0]
        t = d[off:off+1]
        payload = d[off+1:off+csz]
        off += csz
        if t == b"N": out += payload
        elif t == b"Z": out += zlib.decompress(payload)
        elif t == b"F": out += blte(payload)
        else: raise Exception(f"chunk type {t!r} csz={csz}")
    return out

INST = "d43ee9cb3747ee874170279a9bec4266"
ENC  = "e34946516be7b3209bb489c0e3474512"

m = blte(fetch(INST))
open("/tmp/inst_manifest.bin","wb").write(m)
print(f"install manifest: {len(m)} bytes")
for i in range(0, 64, 16):
    row = m[i:i+16]
    print(f"{i:4d}: " + " ".join(f"{b:02X}" for b in row), "|", "".join(chr(b) if 32<=b<127 else "." for b in row))

e = blte(fetch(ENC))
open("/tmp/encoding.bin","wb").write(e)
print(f"encoding: {len(e)} bytes")
for i in range(0, 48, 16):
    row = e[i:i+16]
    print(f"{i:4d}: " + " ".join(f"{b:02X}" for b in row), "|", "".join(chr(b) if 32<=b<127 else "." for b in row))

names = re.findall(rb"[\x20-\x7e]{5,}", m)
print("names sample:", [n.decode() for n in names[:25]])
print("names count:", len(names))
