#!/bin/bash
# bnet_step12.sh — 302 跟随 + 官网链接挖掘 + nydus 复测
echo "== 302 跟随 =="
curl -sSL --max-time 30 -o /tmp/cn_inst.bin -w 'final:%{url_effective} HTTP:%{http_code} size:%{size_download}\n' \
  'https://downloader.battlenet.com.cn/download/getInstallerForGame?os=mac&gameProgram=BATTLENET_APP&version=Live' 2>&1
file /tmp/cn_inst.bin 2>/dev/null
head -c 200 /tmp/cn_inst.bin 2>/dev/null | strings | head -3
echo "== 官网首页/下载页挖链接 =="
curl -sSL --max-time 15 'https://www.battle.net.cn/download' 2>/dev/null | grep -oE 'https?://[^"]+\.(dmg|zip|pkg|exe)[^"]*' | sort -u | head -10
curl -sSL --max-time 15 'https://www.battle.net.cn/' 2>/dev/null | grep -oE 'https?://[^"]*(download|installer)[^"]*' | sort -u | head -10
echo "== nydus 复测（长超时）=="
curl -sS --max-time 20 -o /tmp/geoip.out -w 'geoip HTTP:%{http_code} t:%{time_total}\n' 'http://nydus.battle.net/geoip' 2>&1
head -c 200 /tmp/geoip.out 2>/dev/null; echo
curl -sS --max-time 20 -o /dev/null -w 'nydus-https HTTP:%{http_code} t:%{time_total}\n' 'https://nydus.battle.net/' 2>&1
