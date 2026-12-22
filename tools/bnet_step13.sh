#!/bin/bash
# bnet_step13.sh — 解压 CN 安装器 + 验证端点 + 启动 + 监控
cd ~/Downloads || exit 1
cp /tmp/cn_inst.bin ~/Downloads/bnet_setup_cn.zip
rm -rf /tmp/bnet_setup_cn
mkdir -p /tmp/bnet_setup_cn
unzip -o -q bnet_setup_cn.zip -d /tmp/bnet_setup_cn
APP=$(find /tmp/bnet_setup_cn -maxdepth 3 -name '*.app' | head -1)
echo "APP=$APP"
xattr -dr com.apple.quarantine "$APP" 2>/dev/null
BIN="$APP/Contents/MacOS/"*Setup*
ls -la "$APP/Contents/MacOS/" | head
echo "-- CN 端点确认 --"
strings $BIN | grep -E 'battle\.net|battlenet\.com\.cn' | grep -vE '^[ZNSt_]' | sort -u | head -15
echo "-- 启动 --"
pkill -9 -f "Battle.net" 2>/dev/null
sleep 1
open "$APP"
sleep 30
echo "-- 进程 --"
pgrep -fl -i battle | head -5
echo "-- 最新 setup 日志 --"
LOG=$(ls -t /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null | head -1)
echo "LOG=$LOG"
tail -25 "$LOG" 2>/dev/null
echo "-- /Applications --"
ls -d /Applications/Battle* 2>/dev/null || echo NOT_YET
echo "-- 窗口 --"
osascript -e 'tell application "System Events" to tell (first process whose name contains "Battle") to get {name of windows, name of UI elements of window 1}' 2>&1 | head -5
