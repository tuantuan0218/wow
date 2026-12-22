#!/bin/bash
# bnet_step21.sh — 父目录权限 + 老日志提权痕迹
echo "-- /Users/Shared/Battle.net 权限 --"
ls -lad /Users/Shared/Battle.net /Users/Shared/Battle.net/Agent /Users/Shared/Blizzard /Applications 2>/dev/null
echo "-- root 属主文件清单 --"
find /Users/Shared/Battle.net -user root 2>/dev/null | head -15
echo "-- 老日志里 RESTART_ELEVATE 痕迹 --"
grep -l "RESTART_ELEVATE" /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null
grep -h "RESTART_ELEVATE\|Respawning\|permission" /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-20261221T163605.log 2>/dev/null | head -8
echo "-- 老日志(16:36)尾部流程 --"
grep -E "State:|STATE_" /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-20261221T163605.log | head -20
