#!/bin/bash
# net_probe_air.sh — 艾尔→CN 登录服可达性
for H in cn.actual.battlenet.com account.battlenet.com; do
  echo "=== $H"
  ping -c 1 -t 3 $H 2>&1 | head -2
  curl -sI -m 6 "https://$H" 2>&1 | head -2
done
echo "=== current WoW conn state (open sockets of 82779)"
sudo lsof -p 82779 2>/dev/null | grep -iE "TCP|UDP|net" | head -6
