#!/bin/bash
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT"
echo ===KILL_ALL_SETUP===
sudo pkill -9 -f 'Battle.net-Setup'; sleep 2
echo "left=$(pgrep -f 'Battle.net-Setup' | wc -l | tr -d ' ')"
echo ===RELAUNCH_FRESH===
launchctl asuser 501 sudo -u zhaozicheng open -a "/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app" --args --installpath="/Applications/Battle.net.app" 2>&1
sleep 8
ps aux | grep 'Battle.net-Setup' | grep -v grep | awk '{print $2, $3"%cpu", $11}' | head -3
echo ===WATCH_POST_20S===
sudo tcpdump -l -i lo0 -A -s0 "dst port $PORT" -c 300 2>/dev/null > /tmp/cap4.txt &
TP=$!
sleep 20
sudo kill $TP 2>/dev/null
echo "cap4_bytes=$(wc -c < /tmp/cap4.txt)  POST_count=$(grep -c 'POST /install' /tmp/cap4.txt)"
grep -A5 -m1 'POST /install' /tmp/cap4.txt | tr -d '\r' | head -10
echo ===DONE===
