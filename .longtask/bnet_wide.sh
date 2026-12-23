#!/bin/bash
echo ===WIDE_PROCS===
ps aux | grep -iE 'battle.net|cef|blizzard' | grep -v grep | awk '{print $2, $3"%", substr($0, index($0,$11), 120)}'
echo ===AGENT_OPS===
ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-*.log | head -2
grep -hE 'installed|playable|version|install' "$(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-*.log | head -1)" | tail -8 | cut -c1-200
echo ===AGENT_LOG_TAIL===
tail -8 "$(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Agent-*.log | head -1)" | cut -c1-200
echo ===DONE===
