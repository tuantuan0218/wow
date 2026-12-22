#!/bin/bash
# bnet_step23.sh — 伪装已提权：直接带 --elevated 启动
pkill -9 -f "Battle.net-Setup" 2>/dev/null
pkill -9 -f "SecurityAgent" 2>/dev/null
sleep 1
BIN=/tmp/bnet_setup_cn/Battle.net-Setup-CN.app/Contents/MacOS/Battle.net-Setup
nohup "$BIN" --cmdver=2 --elevated --locale=zhCN --mode=setup --region=CN --session=2355538938880790294 >/tmp/bnet_elevated.log 2>&1 &
echo "launched pid=$!"
sleep 35
echo "-- 进程 --"
pgrep -fl -i "battle|SecurityAgent" | head -6
echo "-- nohup 输出 --"
tail -10 /tmp/bnet_elevated.log 2>/dev/null
echo "-- 最新日志 --"
LOG=$(ls -t /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null | head -1)
tail -30 "$LOG" 2>/dev/null
echo "-- /Applications --"
ls -d /Applications/Battle* 2>/dev/null || echo NOT_YET
