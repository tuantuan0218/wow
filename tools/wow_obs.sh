#!/bin/bash
# wow_obs.sh — WoW 观测快照（Logs 大小 + 进程 CPU/time）
echo "--- Logs:"
ls -lat '/Applications/World of Warcraft/_forever_/Logs/' | head -5
echo "--- CPU:"
ps aux | grep -i 'world of warcraft' | grep -v grep | cut -c1-120 | head -3
