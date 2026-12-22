#!/usr/bin/env python3
# tact_probe_all.py — 全量探测 bnt002 数据存在性
import struct, urllib.request, urllib.error, concurrent.futures as cf

BASE = "http://blzdist-phx.necdn.leihuo.netease.com"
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

def ekey_of(ck):
    st = 0
    while True:
        i = enc.find(ck, st)
        if i < 0: return None
        if i % 32 == 0 or True:
            return enc[i+16:i+32]
        st = i+1

def head(h, kind):
    if h is None: return False, "noek"
    u = f"{BASE}/tpr/bnt002/{kind}/{h[0:2]}/{h[2:4]}/{h}"
    req = urllib.request.Request(u, headers={"Range": "bytes=0-3"})
    try:
        r = urllib.request.urlopen(req, timeout=15)
        return True, r.headers.get("Content-Range") or r.headers.get("Content-Length")
    except urllib.error.HTTPError as e:
        return False, e.code
    except Exception as e:
        return False, str(e)[:40]

with cf.ThreadPoolExecutor(16) as ex:
    rs_ek = list(ex.map(lambda e: head(ekey_of(e[0]), "data"), entries))
    rs_ck = list(ex.map(lambda e: head(e[0], "data"), entries))

ok_ek = sum(1 for ok,_ in rs_ek if ok)
ok_ck = sum(1 for ok,_ in rs_ck if ok)
print(f"EKey 直取: {ok_ek}/{len(entries)} 存在")
print(f"CKey 直取: {ok_ck}/{len(entries)} 存在")
for (ck,sz,name),(ok,info) in zip(entries, rs_ek):
    if ok and name.startswith("Battle.net.app"):
        print(f"  mac-ok: {name[-40:]} size={info}")
