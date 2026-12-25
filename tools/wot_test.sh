#!/bin/bash
# wot_test.sh — 激活 WoW + 注入击键 + 看日志反应（会话已登录 09:43 后）
cat > /tmp/s2.scpt <<'EOF'
tell application "System Events" to set frontmost of app process "World of Warcraft" to true
deley 2
tell application "System Events" to keystroke " "
deley 1
tell application "System Events" to keystroke return
EOF
sudo launchctl asuser 501 osascript /tmp/s2.scpt 2>&1
echo "osascript rc=$?"
sleep 3
echo "--- Logs dir ---"
ls -lat /Users/zhaozicheng/WTF/Logs/ 2>/dev/null | head -6
echo "--- proc ---"
ps aux | grep "World of Warcraft" | grep -v grep | awk '{print $2, $3, $4}' | head -3
