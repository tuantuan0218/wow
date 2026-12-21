#!/bin/bash
# bnet_diag.sh — 诊断 Battle.net-Setup 是否在下载/等人点按钮
set -x
echo '--- 进程'
pgrep -fl -i battle | head
echo '--- 11880 网络'
lsof -p 11880 -i 2>/dev/null | head -8
echo '--- App 支持数据'
du -sh "$HOME/Library/Application Support/Battle.net" 2>/dev/null
echo '--- 两处 Applications'
ls -d /Applications/Battle.net.app "$HOME/Applications/Battle.net.app" 2>/dev/null
echo '--- 截屏'
screencapture -x /tmp/air_screen.png 2>&1
ls -lh /tmp/air_screen.png 2>/dev/null
