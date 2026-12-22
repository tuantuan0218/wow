#!/usr/bin/env python3
# tact_install_bna.py — 从国服 CDN 手动安装 Battle.net.app（containerless NGDP）
# 产物: /Applications/Battle.net.app
import urllib.request, struct, zlib, hashlib, os, sys, time

BASE  = "http://blzdist-phx.necdn.leihuo.netease.com"
PROD  = "tpr/bnt002"
DEST  = "/Applications"
INST_EKEY = "d43ee9cb3747ee874170279a9bec4266"

def url(h): return f"{BASE}/{PROD}/data/{h[0:2]}/{h[2:4]}/{h}"

def fetch_raw(h, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(url(h), timeout=60).read()
        except Exception as e:
            if i == tries-1: raise
            time.sleep(2)
            print(f"  retry {h[:8]}: {e}")

def blte(d):
    assert d[:4] == b"BLTE", f"magic {d[:4]!r}"
    hdr = struct.unpack(">I", d[4:8])[0]
    if hdr == 0:
        t, p = d[8:9], d[9:]
        if t == b"N": return p
        if t == b"Z": return zlib.decompress(p)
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
        else: raise Exception(f"chunk type {t!r}")
    return out

def parse_manifest(m):
    # entry = CKey[16] + u32BE size + name\0；锚点定位 entry 表
    anchor = m.find(b"Battle.net Launcher.exe")
    if anchor < 0: raise Exception("anchor not found")
    start = anchor - 20
    assert start > 0
    off = start
    entries = []
    while off + 21 <= len(m):
        ckey = m[off:off+16]
        size = struct.unpack(">I", m[off+16:off+20])[0]
        end = m.find(b"\x00", off+20)
        if end < 0: break
        name = m[off+20:end].decode("utf-8", "replace")
        if not name or len(name) > 500: break
        entries.append((ckey, size, name))
        off = end + 1
    return entries

ENC_EKEY = "e34946516be7b3209bb489c0e3474512"

def load_encoding():
    e = blte(fetch_raw(ENC_EKEY))
    print(f"encoding: {len(e)} bytes")
    return e

def find_ekeys(enc, ckey):
    """暴力扫描: 找到所有 CKey→EKey 映射"""
    out = []
    start = 0
    while True:
        i = enc.find(ckey, start)
        if i < 0: break
        if i + 32 <= len(enc):
            out.append(enc[i+16:i+32])
        start = i + 1
    return out

def main():
    print("下载 install manifest / encoding ...")
    m = blte(fetch_raw(INST_EKEY))
    print(f"manifest: {len(m)} bytes")
    entries = parse_manifest(m)
    print(f"entries 总数: {len(entries)}")
    targets = [(c,s,n) for c,s,n in entries if n.startswith("Battle.net.app/")]
    total = sum(s for _,s,_ in targets)
    print(f"mac bundle 文件数: {len(targets)}, 总计 {total/1e6:.1f} MB")
    enc = load_encoding()
    done = 0; fail = []
    t0 = time.time()
    for i,(ckey,size,name) in enumerate(targets):
        dest = os.path.join(DEST, name)
        if os.path.exists(dest) and os.path.getsize(dest) == size:
            done += size
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            ekeys = find_ekeys(enc, ckey)
            if not ekeys: raise Exception("no EKey in encoding")
            data = None; last = None
            for ek in ekeys:
                try:
                    data = blte(fetch_raw(ek.hex())); break
                except Exception as ex:
                    last = ex
            if data is None: raise Exception(f"all ekeys failed: {last}")
            if hashlib.md5(data).digest() != ckey:
                raise Exception("MD5 mismatch")
            with open(dest, "wb") as f: f.write(data)
            done += len(data)
        except Exception as e:
            fail.append((name, str(e)))
            print(f"  FAIL {name}: {e}")
            continue
        if i % 25 == 0 or i == len(targets)-1:
            pct = 100.0*done/max(total,1)
            el = time.time()-t0
            print(f"[{i+1}/{len(targets)}] {pct:5.1f}%  {done/1e6:7.1f}MB  {el:5.0f}s")
    print(f"完成: 成功 {len(targets)-len(fail)}/{len(targets)}, 失败 {len(fail)}")
    if fail:
        for n,e in fail[:20]: print("  FAIL:", n, e)
        sys.exit(2)
    # 可执行位
    for c,s,n in targets:
        p = os.path.join(DEST, n)
        if "/MacOS/" in n or n.endswith(".so") or "/Frameworks/" in n and "/Versions/" in n and "/Libraries/" in n:
            try: os.chmod(p, 0o755)
            except: pass
    print("OK: Battle.net.app 安装完成")

if __name__ == "__main__":
    main()
