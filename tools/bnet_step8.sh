#!/bin/bash
# bnet_step8.sh — 网络诊断：代理端口 + 暴雪端点 直连 vs 代理
echo "-- clash port listening? --"
lsof -iTCP:17897 -sTCP:LISTEN 2>/dev/null | head -3
nc -z -G 2 127.0.0.1 17897 2>&1 && echo PORT17897_OPEN || echo PORT17897_CLOSED
echo "-- 直连 battle.net --"
curl -sS --max-time 10 -o /dev/null -w 'battle.net HTTP:%{http_code} t:%{time_total}\n' https://www.battle.net/ 2>&1
echo "-- 直连 geoip/locator --"
curl -sS --max-time 10 -o /dev/null -w 'locator HTTP:%{http_code} t:%{time_total}\n' https://locator.battle.net/ 2>&1
curl -sS --max-time 10 -w 'geoip HTTP:%{http_code} t:%{time_total}\n' https://geoip.battle.net/ 2>&1 | head -2
echo "-- 经代理 17897 --"
curl -sS -x http://127.0.0.1:17897 --max-time 15 -o /dev/null -w 'via-proxy battle.net HTTP:%{http_code} t:%{time_total}\n' https://www.battle.net/ 2>&1
curl -sS -x http://127.0.0.1:17897 --max-time 15 -o /dev/null -w 'via-proxy locator HTTP:%{http_code} t:%{time_total}\n' https://locator.battle.net/ 2>&1
echo "-- 上次 setup 日志尾 --"
tail -15 /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-20261221T163605.log 2>/dev/null
