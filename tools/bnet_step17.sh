#!/bin/bash
# bnet_step17.sh — 官方 CDN 服务器列表
for V in https://cn.version.battlenet.com.cn https://us.version.battle.net; do
  echo "== $V agent cdns =="
  curl -sS --max-time 10 -w '\nHTTP:%{http_code}\n' "$V/v2/products/agent/cdns" 2>&1 | head -25
done
