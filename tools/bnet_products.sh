#!/bin/bash
# bnet_products.sh — 在国服端点+代理上扫产品名变体
set -x
CN='https://cn.version.battlenet.com.cn/App'
for p in bna battlenet desktop BNA BattleNet; do
  echo "--- CN $p"
  curl -sS --max-time 12 -o /tmp/cn_$p.json -w '%{http_code} %{size_download}\n' "$CN/$p/setup/app"
  head -c 300 /tmp/cn_$p.json 2>/dev/null; echo
done
echo '=== 经代理 nydus bna'
curl -sS -x http://127.0.0.1:17897 --max-time 20 -o /tmp/ny_bna.json -w '%{http_code} %{size_download}\n' \
  'https://nydus.battle.net/App/bna/setup/app'
head -c 500 /tmp/ny_bna.json 2>/dev/null; echo
