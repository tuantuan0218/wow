#!/bin/bash
# bnet_step14.sh — 提权后状态侦查
echo "-- 所有 battle 进程 --"
pgrep -fl -i "battle|SecurityAgent" | head -10
echo "-- 最新 3 个 setup 日志 --"
ls -t /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null | head -3
LOG=$(ls -t /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null | head -1)
echo "LOG=$LOG"
tail -30 "$LOG" 2>/dev/null
echo "-- sudo 免密测试 --"
sudo -n true 2>&1 && echo SUDO_NOPASSWD_OK || echo SUDO_NEEDS_PASSWORD
echo "-- 用户组 --"
id
echo "-- Mac 时钟 --"
date
