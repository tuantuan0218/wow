#!/bin/bash
# wow_err2.sh — 最新错误内容 + WTF 目录
cd "/Applications/World of Warcraft/_forever_/Errors" 2>/dev/null || exit 1
ls -lat | head -4
NEW=$(ls -t | head -1)
echo "=== newest $NEW"
head -c 900 "$NEW"
echo ""
echo "=== WTF tree"
ls -laR "/Applications/World of Warcraft/_forever_/WTF/" 2>/dev/null | head -20
