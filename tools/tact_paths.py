#!/usr/bin/env python3
# tact_paths.py — 探测数据文件的真实存储路径
import urllib.request, urllib.error, hashlib

BASE = "http://blzdist-phx.necdn.leihuo.netease.com"

def try_url(u):
    try:
        r = urllib.request.urlopen(u, timeout=20)
        d = r.read(64)
        return f"200 len={r.headers.get('Content-Length')} head={d[:8]!r}"
    except urllib.error.HTTPError as e:
        return f"{e.code}"
    except Exception as e:
        return f"ERR {e}"

# 失败样例: Info.plist EKey
eks = {
  "Info.plist(404)": "16df05cc213b62035b896f7d46db43f9",
  "CodeResources(成功)": "845e103f7d567614cd90238b9fba1e0b",
  "encoding(已知通)": "e34946516be7b3209bb489c0e3474512",
}
prefixes = [
  "tpr/bnt002/data", "tpr/bnt002/blob", "tpr/bnt002/d", "data", "tpr/data",
  "tpl/bnt002/data", "tpr/bnt002/Data", "bnt002/data",
]
for label, ek in eks.items():
    print(f"== {label} {ek[:12]} ==")
    for p in prefixes:
        u = f"{BASE}/{p}/{ek[0:2]}/{ek[2:4]}/{ek}"
        print("   ", try_url(u), p)
    u = f"{BASE}/tpr/bnt002/data/{ek}"
    print("   ", try_url(u), "(flat)")
