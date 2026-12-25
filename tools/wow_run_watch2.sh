#!/bin/bash
# wow_run_watch2.sh — 杀 Blizzard Error 弹窗/旧游戏 → 重拉 → 长采样 CPU/logs
L="/Applications/World of Warcraft/_forever_/Logs"
sudo pkill -f 'Blizzard Error.app' 2>/dev/null
sudo pkill -f 'World of Warcraft.app' 2>/dev/null
sleep 2
echo "procs before: $(ps aux | grep -ciE 'world of warcraft|blizzard')"
sudo launchctl asuser 501 open -a '/Applications/World of Warcraft/_forever_/World of Warcraft.app'
for i in 3 7 12 20; do
  sleep 4
  echo "--- +${i}s"
  ps aux | grep -iE 'world of warcraft|blizzard' | grep -v grep | awk '/World of Warcraft.app/ {print $2, $3, $10}' | head -3
done
echo "--- logs sizes"
ls -la "$L" 2>/dev/null | head -8
echo "--- General tail"
tail -c 400 "$L/General.log" 2>/dev/null
