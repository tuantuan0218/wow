#!/bin/bash
# wow_trace.sh — 跑一次完整录制：杀窗→open -a→tail -f 45s→全量 log 快照
L="/Applications/World of Warcraft/_forever_/Logs"
sudo pkill -f 'Blizzard Error.app' 2>/dev/null
sudo pkill -f 'World of Warcraft.app' 2>/dev/null
sleep 1
(cat "$L"/*.log 2>/dev/null > /tmp/logte_pre.txt) 2>/dev/null
( for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do sleep 3; echo "--- t+$((i*3))s $(ps aux | grep -c 'World of Warcraft.app/') procs"; done ) > /tmp/logte_ps.txt 2>&1 &
sudo launchctl asuser 501 open -a '/Applications/World of Warcraft/_forever_/World of Warcraft.app'
sleep 46
echo "=== ps timeline"
cat /tmp/logte_ps.txt
echo "=== logs after run (sizes)"
ls -lat "$L" | head -8
echo "=== General.log full"
cat "$L/General.log" 2>/dev/null | tail -c 1200
echo "=== WowConnection full"
cat "$L/WowConnection.log" 2>/dev/null | tail -c 600
