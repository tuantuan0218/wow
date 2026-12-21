#!/bin/bash
# bnet_probe4.sh — 钉死 clash 出口↔暴雪 的坏点 + 测国服端点直连
set -x
P='http://127.0.0.1:17897'
echo '=== 1 经代理 apple.com（对照）'
curl -sS -x $P --max-time 20 -o /dev/null -w '%{http_code}\n' https://www.apple.com
echo '=== 2 经代理 www.battle.net'
curl -sS -x $P --max-time 20 -o /dev/null -w '%{http_code}\n' https://www.battle.net/
echo '=== 3 经代理 官方安装器直链'
curl -sS -x $P --max-time 30 -o /tmp/bn_setup2.bin -w '%{http_code} %{size_download}\n' \
  'https://www.battle.net/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live'
file /tmp/bn_setup2.bin 2>/dev/null
echo '=== 4 直连 国服端点（不走代理）'
curl -sS --max-time 15 -o /tmp/cn_manifest.json -w '%{http_code} %{size_download}\n' \
  'https://cn.version.battlenet.com.cn/App/Battle.net/setup/app'
head -c 500 /tmp/cn_manifest.json 2>/dev/null; echo
