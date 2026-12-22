#!/bin/bash
# bnet_step15.sh — CN Agent 协议端点探测
V=https://cn.version.battlenet.com.cn
echo "== agent versions =="
curl -sS --max-time 10 -w '\nHTTP:%{http_code}\n' "$V/v2/products/agent/versions" 2>&1 | head -8
echo "== battle.net versions =="
curl -sS --max-time 10 -w '\nHTTP:%{http_code}\n' "$V/v2/products/battle.net/versions" 2>&1 | head -8
echo "== agent blob/product =="
curl -sS --max-time 10 -o /tmp/agent_blob.json -w 'HTTP:%{http_code} size:%{size_download}\n' "$V/v2/products/agent/blob/product" 2>&1
head -c 600 /tmp/agent_blob.json 2>/dev/null; echo
echo "== battle.net blob/product =="
curl -sS --max-time 10 -o /tmp/bn_blob.json -w 'HTTP:%{http_code} size:%{size_download}\n' "$V/v2/products/battle.net/blob/product" 2>&1
head -c 400 /tmp/bn_blob.json 2>/dev/null; echo
echo "== 国际版对照（us.version.battle.net） =="
curl -sS --max-time 8 -w '\nHTTP:%{http_code}\n' 'https://us.version.battle.net/v2/products/agent/versions' 2>&1 | head -5
