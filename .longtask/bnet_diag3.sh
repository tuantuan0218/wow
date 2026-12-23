#!/bin/bash
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
echo ===KICK_VNC===
sudo launchctl kickstart -k system/com.apple.screensharing 2>&1 && echo KICK_OK
sleep 3
lsof -nP -iTCP:5900 -sTCP:LISTEN 2>/dev/null | head -3
echo ===SETUP_NOW===
ps aux | grep 'Battle.net-Setup' | grep -v grep | awk '{print $2, $3"%cpu"}'
echo ===RECENT_SETUP_LOGS===
find /Users/zhaozicheng/Library/'Application Support' /Users/Shared -name '*battle.net*' -mmin -30 2>/dev/null | head -8
NEWLOG=$(ls -t /Users/zhaozicheng/Library/'Application Support'/Battle.net/Logs/battle.net-*.log 2>/dev/null | head -1)
echo "newlog=$NEWLOG"
[ -n "$NEWLOG" ] && tail -30 "$NEWLOG" | cut -c1-200
echo ===CRASH===
ls -lt /Users/zhaozicheng/Library/Logs/DiagnosticReports/ 2>/dev/null | head -5
echo ===DONE===
