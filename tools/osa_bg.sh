#!/bin/bash
# osa_bg.sh — 后台跑 osascript，8s 超时读结果（防 Apple 事件挂死）
# 用法: osa_bg.sh <scriptfile>
rm -f /tmp/osa.out 2>/dev/null
(sudo launchctl asuser 501 osascript "$1" > /tmp/osa.out 2>&1 &)
sleep 8
echo "--- out:"
cat /tmp/osa.out 2>/dev/null | head -6
echo "--- (end)"
