#!/bin/bash
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT  setup_alive=$(pgrep -f 'Battle.net-Setup' | tr '\n' ' ')"
echo ===TRY_REPLAY_TOKEN===
curl -s -m 15 -i -X POST "http://127.0.0.1:$PORT/install/battle.net" \
  -H 'Authorization: 14915684758719266510' -H 'pid: 1415' -H 'Content-Type: text/plain' \
  --data '{"language":["zhCN"],"shortcut":"all","tome_torrent":"","finalized":true}' | head -20
echo
echo ===VERIFY_12S===
sleep 12
tail -8 "$(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-*.log 2>/dev/null | head -1)" 2>/dev/null | cut -c1-200
echo ===DONE===
