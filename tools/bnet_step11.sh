#!/bin/bash
# bnet_step11.sh — 国服安装器探测 + nydus DNS/连通细节
echo "-- nydus DNS --"
dscacheutil -q host -a name nydus.battle.net | head -4
echo "-- 国服安装器候选 --"
for u in \
  'https://downloader.battlenet.com.cn/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live' \
  'https://downloader.battle.net.cn/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live' \
  'https://battleety.battlenet.com.cn/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live' \
  'https://www.battle.net.cn/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live'; do
  curl -sS --max-time 10 -o /tmp/cn_try.bin -w "%{http_code} %{size_download} $u\n" "$u" 2>&1 | tail -1
  file /tmp/cn_try.bin 2>/dev/null | head -1
  head -c 100 /tmp/cn_try.bin 2>/dev/null | strings | head -2
done
