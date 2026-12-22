#!/bin/bash
# bnet_step24.sh — 完整流程日志分析
LOG=$(ls -t /Users/Shared/Battle.net/Setup/bna*/Logs/*.log 2>/dev/null | head -1)
echo "LOG=$LOG"
echo "== STATE 流程 =="
grep -E "State:|STATE_|Respawning|RESTART|Download|download|Install|install.*Agent|agent" "$LOG" | grep -vE "repair|Repair" | head -40
echo "== 错误 =="
grep -E "^E |exception|ERROR" "$LOG" | head -10
echo "== Agent 目录现状 =="
ls -la /Users/Shared/Battle.net/Agent/ 2>/dev/null | head -12
echo "== Setup 目录 =="
find /Users/Shared/Battle.net/Setup -maxdepth 2 -newer /tmp/bnet_step22.sh 2>/dev/null | head -10
du -sh /Users/Shared/Battle.net/Agent /Users/Shared/Battle.net/Setup 2>/dev/null
