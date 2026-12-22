#!/bin/bash
# bnet_step9.sh — DNS 诊断 + 二进制里的关键域名
echo "-- 系统DNS --"
scutil --dns 2>/dev/null | grep nameserver | head -5
echo "-- 二进制中的 URL 域名 --"
BIN=/tmp/bnet_setup/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup
strings "$BIN" | grep -oE '[a-z0-9.-]+(battle\.net|blizzard\.com|blizzardtop)[a-z.]*' | sort -u | head -25
echo "-- 各域名解析测试（系统DNS） --"
for h in geoip.battle.net locator.battle.net setpub.battle.net us.version.battle.net dist.blizzard.com level3.battle.net bnetproduct.battle.net edge.blizzardtop.com; do
  r=$(dscacheutil -q host -a name "$h" 2>/dev/null | grep ip_address | head -1)
  echo "$h -> ${r:-FAIL}"
done
echo "-- 用 223.5.5.5 解析 --"
for h in geoip.battle.net locator.battle.net; do
  echo "$h @223.5.5.5 -> $(dig +short +time=3 +tries=1 @223.5.5.5 $h 2>/dev/null | tr '\n' ' ')"
done
echo "-- 用 8.8.8.8 解析 --"
for h in geoip.battle.net locator.battle.net; do
  echo "$h @8.8.8.8 -> $(dig +short +time=3 +tries=1 @8.8.8.8 $h 2>/dev/null | tr '\n' ' ')"
done
