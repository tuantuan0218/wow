#!/bin/bash
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT"
echo ===OPEN_DIRECT===
open -a "/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app" --args --installpath="/Applications/Battle.net.app" 2>&1 && echo OPEN_OK
sleep 8
ps aux | grep 'Battle.net-Setup' | grep -v grep | awk '{print $2, $3"%cpu"}' | head -3
echo ===WATCH_POST_25S===
sudo -n tcpdump -l -i lo0 -A -s0 "dst port $PORT" -c 300 2>/dev/null > /tmp/cap5.txt &
TP=$!
sleep 25
sudo -n kill $TP 2>/dev/null
echo "cap5_bytes=$(wc -c < /tmp/cap5.txt)  POST_count=$(grep -c 'POST /install' /tmp/cap5.txt)"
grep -A5 -m1 'POST /install' /tmp/cap5.txt | tr -d '\r' | head -10
echo ===DONE===
