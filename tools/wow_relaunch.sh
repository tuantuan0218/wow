#!/bin/bash
# wow_relaunch.sh — 杀僵死 WoW 本体 + asuser open -a 重拉 + 观测
sudo pkill -f 'World of Warcraft.app'
echo "killed rc=$?"
sleep 2
sudo launchctl asuser 501 open -a '/Applications/World of Warcraft/_forever_/World of Warcraft.app'
echo "open rc=$?"
sleep 8
echo "--- after 8s"
ps aux | grep -i 'world of warcraft' | grep -v grep | cut -c1-120 | head -3
ls -lat '/Applications/World of Warcraft/_forever_/Logs/' | head -5
