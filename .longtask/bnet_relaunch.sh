#!/bin/bash
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
echo ===KILL_ZOMBIE===
sudo pkill -f 'Battle.net-Setup' 2>/dev/null; echo "setup kill rc=$?"
sleep 2
ps aux | grep 'Battle.net-Setup' | grep -v grep | wc -l
echo ===RELAUNCH===
launchctl asuser 501 sudo -u zhaozicheng open -a "/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app" --args --installpath="/Applications/Battle.net.app" 2>&1
sleep 6
ps aux | grep 'Battle.net-Setup' | grep -v grep | awk '{print $2, $3"%cpu"}'
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT"
echo ===WATCH_POST_15S===
sudo tcpdump -l -i lo0 -A -s0 "dst port $PORT" -c 200 2>/dev/null > /tmp/cap3.txt &
TP=$!
sleep 15
sudo kill $TP 2>/dev/null
echo "cap3_bytes=$(wc -c < /tmp/cap3.txt)  POST_count=$(grep -c 'POST /install' /tmp/cap3.txt)"
grep -A4 -m2 'POST /install' /tmp/cap3.txt | tr -d '\r' | head -12
echo ===DONE===
