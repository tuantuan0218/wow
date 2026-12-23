#!/bin/bash
# 战网免GUI安装重放 v2 (12-23): 抓Setup新鲜token -> finalized:true 重放
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT"
echo ===CAPTURE===
timeout 18 sudo tcpdump -i lo0 -A -s0 "dst port $PORT and tcp[13] & 8 != 0" 2>/dev/null > /tmp/cap.txt
echo "cap_bytes=$(wc -c < /tmp/cap.txt)"
AUTH=$(grep -A4 'POST /install' /tmp/cap.txt | grep -m1 -i '^Authorization:' | tr -d '\r')
PIDH=$(grep -A4 'POST /install' /tmp/cap.txt | grep -m1 -i '^pid:' | tr -d '\r')
echo "RAW_AUTH=[$AUTH]"
echo "RAW_PID=[$PIDH]"
[ -z "$AUTH" ] && { echo NO_CAPTURE; head -40 /tmp/cap.txt; exit 1; }
A=$(echo "$AUTH" | sed 's/^[Aa]uthorization: //')
P=$(echo "$PIDH" | sed 's/^[Pp]id: //')
echo ===REPLAY===
curl -s -m 20 -X POST "http://127.0.0.1:$PORT/install/battle.net" \
  -H "Authorization: $A" -H "pid: $P" -H 'Content-Type: text/plain' \
  --data '{"language":["zhCN"],"shortcut":"all","tome_torrent":"","finalized":true}'
echo
echo ===VERIFY===
sleep 15
tail -15 "$(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-*.log 2>/dev/null | head -1)" 2>/dev/null | cut -c1-220
echo ---SIZES---
du -sh /Applications/Battle.net.app /Users/Shared/Battle.net 2>/dev/null
echo ===DONE===
