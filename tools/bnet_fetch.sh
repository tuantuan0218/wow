#!/bin/bash
# bnet_fetch.sh — 借 Windows clash（经 SSH 反向隧道 17897）拉战网完整版清单
set -x
curl -sS -x http://127.0.0.1:17897 --max-time 25 -o /tmp/nydus_manifest.json \
  "https://nydus.battle.net/App/Battle.net/setup/app"
ls -l /tmp/nydus_manifest.json
head -c 800 /tmp/nydus_manifest.json; echo
