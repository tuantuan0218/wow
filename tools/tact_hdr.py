#!/usr/bin/env python3
import urllib.request
BASE = "http://blzdist-phx.necdn.leihuo.netease.com"
h = "d43ee9cb3747ee874170279a9bec4266"
d = urllib.request.urlopen(f"{BASE}/tpr/bnt002/data/{h[0:2]}/{h[2:4]}/{h}", timeout=30).read()
print("total", len(d))
for i in range(0, 96, 16):
    row = d[i:i+16]
    print(f"{i:4d}: " + " ".join(f"{b:02X}" for b in row), "|", "".join(chr(b) if 32<=b<127 else "." for b in row))
