#!/bin/bash
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT"
echo ===SETUP_STATE===
ps aux | grep 'Battle.net-Setup' | grep -v grep | awk '{print $2, $3"%cpu", $10}'
echo ---lsof---
lsof -nP -i TCP:$PORT 2>/dev/null | head -10
echo ===DUMP_LO0===
sudo tcpdump -l -i lo0 -A -s0 "port $PORT" -c 30 2>/dev/null > /tmp/cap2.txt &
TP=$!
sleep 12
sudo kill $TP 2>/dev/null
echo "cap2_bytes=$(wc -c < /tmp/cap2.txt)"
grep -c 'POST /install' /tmp/cap2.txt
echo ===ANY_LOCAL_TRAFFIC===
nettop -p 1415 -L 1 -k time,interface_state,traffic_class 2>/dev/null | head -5
echo ===DONE===
