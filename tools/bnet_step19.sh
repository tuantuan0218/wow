#!/bin/bash
# bnet_step19.sh — config 路径拼法枚举
H=http://blzdist-phx.necdn.leihuo.netease.com
PC=bf4bddf3db7a5e2eb9f36b9304b47816
CC=9710d23d3e98a0472b78f7639f2da290
for p in \
  "/tpr/bnt001/tpr/configs/data/$CC" \
  "/tpr/configs/data/$CC" \
  "/tpr/bnt001/configs/data/$CC" \
  "/tpr/bnt001/config/$CC" \
  "/bnt001/tpr/configs/data/$CC" \
  "/tpr/bnt001/9710d23d3e98a0472b78f7639f2da290"; do
  code=$(curl -sS --max-time 10 -o /tmp/try_cc.txt -w '%{http_code}' "$H$p" 2>/dev/null)
  size=$(stat -f%z /tmp/try_cc.txt 2>/dev/null)
  echo "$code $size $p"
  if [ "$code" = "200" ]; then echo "--- CDN CONFIG ---"; cat /tmp/try_cc.txt; break; fi
done
