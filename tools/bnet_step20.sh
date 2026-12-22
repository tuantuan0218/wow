#!/bin/bash
# bnet_step20.sh — 国际 CDN 连通 + nydus CN 变体 + setup/app 端点
echo "== 国际 CDN 主机解析/连通 =="
for h in level3.blizzard.com us.cdn.blizzard.com level3.ssl.blizzard.com; do
  ip=$(dscacheutil -q host -a name $h 2>/dev/null | grep ip_address | head -1)
  code=$(curl -sS --max-time 8 -o /dev/null -w '%{http_code}' "http://$h/" 2>/dev/null)
  echo "$h -> ${ip:-DNS_FAIL} HTTP:$code"
done
CC=9710d23d3e98a0472b78f7639f2da290
PC=bf4bddf3db7a5e2eb9f36b9304b47816
echo "== 国际 TACT config 试拉 =="
for u in "http://level3.blizzard.com/tpr/bnt001/config/$CC" "http://us.cdn.blizzard.com/tpr/bnt001/config/$CC" "http://level3.blizzard.com/tpr/agent/config/$CC"; do
  code=$(curl -sS --max-time 10 -o /tmp/t.txt -w '%{http_code}' "$u" 2>/dev/null)
  size=$(stat -f%z /tmp/t.txt 2>/dev/null)
  echo "$code $size $u"
  [ "$code" = "200" ] && { echo "--- OK 内容头 ---"; head -c 500 /tmp/t.txt; break; }
done
echo "== nydus CN 变体 DNS =="
for h in nydus.battlenet.com.cn nydus.battle.net.cn; do
  ip=$(dscacheutil -q host -a name $h 2>/dev/null | grep ip_address | head -1)
  echo "$h -> ${ip:-DNS_FAIL}"
done
echo "== setup/app 端点 =="
for u in \
  'https://cn.version.battlenet.com.cn/App/agent/setup/app' \
  'https://cn.version.battlenet.com.cn/App/battle.net/setup/app' \
  'https://cn.version.battlenet.com.cn/App/battle.net-launcher/setup/app'; do
  curl -sS --max-time 10 -w "\nHTTP:%{http_code} $u\n" "$u" 2>&1 | head -8
done
