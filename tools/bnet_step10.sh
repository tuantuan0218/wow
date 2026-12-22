#!/bin/bash
# bnet_step10.sh — GeoIp URL 深挖 + 端点实测
BIN=/tmp/bnet_setup/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup
echo "-- geo/region 相关字符串 --"
strings "$BIN" | grep -iE 'geoip|geo_ip|/geo|region.*http|https.*region|locator|ipinfo|ip-api|amazonaws' | head -20
echo "-- 含 %s 的 URL 模板 --"
strings "$BIN" | grep -E 'https?://|\.battle\.net' | grep -vE '^[ZNSt_]' | sort -u | head -30
echo "== 端点实测 =="
curl -sS --max-time 8 -o /dev/null -w 'nydus HTTP:%{http_code} t:%{time_total}\n' https://nydus.battle.net/ 2>&1
curl -sS --max-time 8 -o /dev/null -w 'telemetry HTTP:%{http_code} t:%{time_total}\n' https://telemetry-in.battle.net/ 2>&1
curl -sS --max-time 8 -w '\nversions HTTP:%{http_code}\n' 'https://us.version.battle.net/v2/products/battle.net/versions' 2>&1 | head -5
curl -sS --max-time 8 -o /dev/null -w 'cn-version HTTP:%{http_code} t:%{time_total}\n' 'https://cn.version.battlenet.com.cn/App/Battle.net/setup/app' 2>&1
