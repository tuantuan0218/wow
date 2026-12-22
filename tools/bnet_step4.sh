#!/bin/bash
# bnet_step4.sh — 清理实例 + 探 osascript 权限 + 深挖二进制参数
pkill -f Battle.net-Setup 2>/dev/null
sleep 1
pgrep -fl -i battle || echo ALL_KILLED
echo "-- osascript system events test --"
osascript -e 'tell application "System Events" to get name of first application process' 2>&1
echo "-- osascript window list of Frontmost --"
osascript -e 'tell application "System Events" to get name of every process whose background only is false' 2>&1
echo "-- strings near installpath --"
BIN=/tmp/bnet_setup/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup
strings "$BIN" | grep -iE -B2 -A2 'installpath' | head -40
echo "-- arg-like tokens --"
strings "$BIN" | grep -E '^(--|[-]{1,2}[a-z]+=?$)' | sort -u | head -30
strings "$BIN" | grep -iE 'game=|uid|product' | grep -vE '^[ZNSt]|^_?N' | head -20
echo "-- defaults domain --"
defaults read net.battle.bootstrapper 2>&1 | head -10
