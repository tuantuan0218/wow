#!/usr/bin/env python3
# tact_fetch_win.py — Windows 侧经代理下载 bna(mac) + agent 全部文件, MD5 校验
import urllib.request, struct, zlib, hashlib, os, sys, time

PROXY = "http://127.0.0.1:7897"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
L3 = "http://level3.blizzard.com"

def url(prod, h): return f"{L3}/tpr/{prod}/data/{h[0:2]}/{h[2:4]}/{h}"

def fetch(prod, h, tries=4, slow=False):
    for i in range(tries):
        try:
            r = opener.open(url(prod, h), timeout=90)
            d = r.read()
            if slow: time.sleep(1.0)
            return d
        except urllib.error.HTTPError as e:
            if e.code in (403,429) and i < tries-1:
                wait = 8 + i*8
                print(f"  403 backoff {wait}s {h[:8]}", flush=True)
                time.sleep(wait)
                continue
            raise
        except Exception as e:
            if i == tries-1: raise
            time.sleep(3)
            print(f"  retry {h[:8]}: {e}", flush=True)
    raise Exception(f"exhausted {h[:8]}")

def blte(d):
    assert d[:4] == b"BLTE", f"magic {d[:4]!r}"
    hdr = struct.unpack(">I", d[4:8])[0]
    if hdr == 0:
        t, p = d[8:9], d[9:]
        if t == b"N": return p
        if t == b"Z": return zlib.decompress(p)
        raise Exception(f"single type {t!r}")
    n = (hdr - 12) // 24
    out = b""; off = hdr
    for i in range(n):
        csz = struct.unpack(">I", d[12+i*24:16+i*24])[0]
        t = d[off:off+1]; payload = d[off+1:off+csz]; off += csz
        if t == b"N": out += payload
        elif t == b"Z": out += zlib.decompress(payload)
        elif t == b"F": out += blte(payload)
        else: raise Exception(f"chunk type {t!r}")
    return out

def parse_manifest(m, anchors):
    for a in anchors:
        idx = m.find(a.encode())
        if idx < 0: continue
        start = idx - 20
        if start < 4: continue
        off = start; entries = []
        while off + 21 <= len(m):
            ckey = m[off:off+16]
            size = struct.unpack(">I", m[off+16:off+20])[0]
            end = m.find(b"\x00", off+20)
            if end < 0: break
            name = m[off+20:end].decode("utf-8","replace")
            if not name or len(name) > 500: break
            entries.append((ckey,size,name))
            off = end + 1
        if len(entries) >= 20 and off >= len(m) - 64:
            return entries
    raise Exception("no valid anchor/chain")

def ekey_map(enc):
    # 暴力建 CKey→EKey 全映射（唯一命中）
    mp = {}
    i = 0
    n = len(enc)
    while True:
        # 线性扫太慢? 20KB 小文件直接每 32 字节对齐 + 逐偏移
        break
    # 逐偏移全扫 (enc 只有 ~20KB, 代价可忽略)
    for i in range(0, n-32):
        ck = enc[i:i+16]
        if ck in mp: continue
        mp.setdefault(ck, []).append(enc[i+16:i+32])
    return mp

def download(prod, inst_ekey, anchors, dest_root, name_filter=None, slow=False):
    m = blte(fetch(prod, inst_ekey))
    print(f"{prod} manifest: {len(m)}B", flush=True)
    enc = blte(fetch(prod, ENCODINGS[prod]))
    print(f"{prod} encoding: {len(enc)}B", flush=True)
    entries = parse_manifest(m, anchors)
    print(f"{prod} entries: {len(entries)}", flush=True)
    targets = [(c,s,n) for c,s,n in entries if (name_filter is None or name_filter(n))]
    total = sum(s for _,s,_ in targets)
    print(f"{prod} 目标: {len(targets)} 文件, {total/1e6:.1f} MB", flush=True)
    ekmap = ekey_map(enc)
    done = 0; fail = []
    t0 = time.time()
    for i,(ck,sz,name) in enumerate(targets):
        dest = os.path.join(dest_root, name)
        if os.path.exists(dest) and os.path.getsize(dest) == sz:
            done += sz; continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        eks = ekmap.get(ck, [])
        data = None; last = None
        for ek in eks:
            try:
                data = blte(fetch(prod, ek.hex(), slow=slow)); break
            except Exception as ex:
                last = ex
                print(f"  ekey {ek.hex()[:8]} fail: {ex}", flush=True)
        if data is None:
            fail.append((name, str(last))); print(f"  FAIL {name}: {last}"); continue
        if hashlib.md5(data).digest() != ck:
            fail.append((name, "MD5")); print(f"  MD5FAIL {name}"); continue
        with open(dest,"wb") as f: f.write(data)
        done += sz
        if i % 10 == 0 or i == len(targets)-1:
            el = time.time()-t0
            print(f"  [{i+1}/{len(targets)}] {100.0*done/max(total,1):5.1f}% {done/1e6:7.1f}MB {el:4.0f}s", flush=True)
    print(f"{prod} 完成: {len(targets)-len(fail)}/{len(targets)}", flush=True)
    for n,e in fail[:15]: print("  FAIL:", n, e, flush=True)
    return fail

ENCODINGS = {
    "bnt002": "e34946516be7b3209bb489c0e3474512",  # bna
    "bnt001": "afd92f011ea5e60fcb94e63655ef9fee",  # agent
}

if __name__ == "__main__":
    root = r"D:\tdsh\wow\bnet_payload"
    fails = []
    fails += download("bnt002", "d43ee9cb3747ee874170279a9bec4266",
                      ["Battle.net Launcher.exe"], os.path.join(root,"bna"),
                      name_filter=lambda n: n.startswith("Battle.net.app/"), slow=True)
    sys.exit(2 if fails else 0)
