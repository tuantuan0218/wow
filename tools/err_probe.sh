#!/bin/bash
# err_probe.sh — 读 Blizzard Error 内容 + WoW Launcher/Game 日志态
cd "/Applications/World of Warcraft/Errors" 2>/dev/null || exit 1
ls -lat | head -5
NEW=$(ls -t | head -1)
echo "=== newest: $NEW ==="
head -c 1500 "$NEW"
echo ""
echo "=== Logs ==="
ls -lat "/Applications/World of Warcraft/_forever_/Logs/" 2>/dev/null | head -6
