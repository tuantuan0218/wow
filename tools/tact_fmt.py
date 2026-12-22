#!/usr/bin/env python3
# tact_fmt.py — 精确定位 install manifest entry 格式
import re
m = open("/tmp/inst_manifest.bin","rb").read()
idx = [x.start() for x in re.finditer(rb"Battle\.net\.app", m)][:6]
for i in idx:
    s = max(0, i-24)
    seg = m[s:i+40]
    print(f"@{i}: " + " ".join(f"{b:02X}" for b in seg))
    print("     pre24:", " ".join(f"{b:02X}" for b in m[s:i]))
print("---- 头部 128 字节 ----")
for i in range(0, 128, 16):
    row = m[i:i+16]
    print(f"{i:4d}: " + " ".join(f"{b:02X}" for b in row), "|", "".join(chr(b) if 32<=b<127 else "." for b in row))
