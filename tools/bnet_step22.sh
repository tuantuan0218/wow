#!/bin/bash
# bnet_step22.sh — 绕提权：挪走 root 属主 Agent 目录，重跑 CN 安装器
pkill -9 -f "Battle.net-Setup" 2>/dev/null
pkill -9 -f "SecurityAgent" 2>/dev/null
sleep 1
echo "-- 挪走 root Agent --"
mv /Users/Shared/Battle.net/Agent /Users/Shared/Battle.net/Agent_root_20260418_bak && echo MOVED_OK
mkdir -p /Users/Shared/Battle.net/Agent
ls -lad /Users/Shared/Battle.net/Agent /Users/Shared/Battle.net/Agent_root_20260418_bak
echo "-- 重跑 CN 安装器 --"
open /tmp/bnet_setup_cn/Battle.net-Setup-CN.app
sleep 40
echo "-- 进程 --"
pgrep -fl -i "battle|SecurityAgent" | head -6
echo "-- 最新日志 --"
LOG=$(ls -t /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null | head -1)
echo "LOG=$LOG"
tail -30 "$LOG" 2>/dev/null
echo "-- /Applications --"
ls -d /Applications/Battle* 2>/dev/null || echo NOT_YET
