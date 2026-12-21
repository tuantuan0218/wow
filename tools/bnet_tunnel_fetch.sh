#!/bin/bash
# bnet_tunnel_fetch.sh — 经 SSH 反向隧道借 Windows clash 拉战网清单
/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -o ConnectTimeout=8 \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
  -R 17897:127.0.0.1:7897 zhaozicheng@air '
curl -sS -x http://127.0.0.1:17897 --max-time 25 \
  -o /tmp/nydus_manifest.json -w "HTTP:%{http_code} SIZE:%{size_download}\n" \
  "https://nydus.battle.net/App/Battle.net/setup/app"
head -c 800 /tmp/nydus_manifest.json; echo'
