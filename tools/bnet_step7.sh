#!/bin/bash
# bnet_step7.sh — 崩溃报告 + Agent 树 + 日志
pkill -9 -f "Blizzard Error" 2>/dev/null
echo "-- crash txt --"
cat "/tmp/bnet_setup/Errors/2026-12-22 04.42.27 Crash.txt" 2>/dev/null | head -30
echo "-- errors dir --"
ls -la /tmp/bnet_setup/Errors/ 2>/dev/null
echo "-- /Users/Shared/Battle.net tree --"
find /Users/Shared/Battle.net -maxdepth 3 | head -30
echo "-- Agent binary --"
ls -la /Users/Shared/Battle.net/Agent/*.exe /Users/Shared/Battle.net/Agent/Agent* 2>/dev/null | head
echo "-- Battle.net.app anywhere? --"
ls -d /Applications/Battle.net.app ~/Applications/Battle.net.app 2>/dev/null || echo NO_APP_YET
echo "-- Agent logs tail --"
ls -t /Users/Shared/Battle.net/Agent/Logs* 2>/dev/null | head -3
find /Users/Shared/Battle.net -name "*.log" 2>/dev/null | head -5
