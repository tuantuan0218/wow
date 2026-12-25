#!/bin/bash
# wow_state.sh — 全量 WoW 状态快照
echo "=== ps (wow/error)"
ps aux | grep -iE "World of Warcraft|Blizzard" | grep -v grep | cut -c1-130 | head -6
echo "=== _forever_/Logs"
ls -lat "/Applications/World of Warcraft/_forever_/Logs/" 2>/dev/null | head -6
echo "=== _forever_ top"
ls -la "/Applications/World of Warcraft/_forever_/" 2>/dev/null | head -10
