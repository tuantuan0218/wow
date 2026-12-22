#!/bin/bash
# bnet_step16.sh — launcher 产品表 + CDN config 探测
V=https://cn.version.battlenet.com.cn
echo "== battle.net-launcher versions =="
curl -sS --max-time 10 -w '\nHTTP:%{http_code}\n' "$V/v2/products/battle.net-launcher/versions" 2>&1 | head -8
echo "== agent CDN config 候选 host =="
CC=9710d23d3e98a0472b78f7639f2da290
for base in \
  'http://level3.battlenet.com.cn' \
  'https://level3.battlenet.com.cn' \
  'http://edge.blizzardtop.com.cn' \
  'https://bnetproduct.battlenet.com.cn' \
  'http://us.cdn.blizzard.com' \
  'http://dist.blizzard.com'; do
  code=$(curl -sS --max-time 8 -o /tmp/cdnconf.txt -w '%{http_code}' "$base/tpr/agent/config/$CC" 2>/dev/null)
  size=$(stat -f%z /tmp/cdnconf.txt 2>/dev/null)
  echo "$code $size $base"
  if [ "$code" = "200" ] && [ "$size" -gt 50 ]; then echo "--- 内容 ---"; cat /tmp/cdnconf.txt; break; fi
done
