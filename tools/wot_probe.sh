#!/bin/bash
# wot_probe.sh — WoW 实态：进程/日志目录/窗口
echo "--- proc (World of Warcraft) ---"
ps aux | grep -i "world of warcraft" | grep -v grep | awk '{print $2, $3, $4}' | head -5
echo "--- WoW data/logs dirs ---"
ls -d "/Applications/World of Warcraft"* 2>/dev/null
ls -lat "/Applications/World of Warcraft/_forever_/Logs" 2>/dev/null | head -5
ls -lat "/Users/zhaozicheng/Library/Application Support/World of Warcraft"* 2>/dev/null | head -8
find /Users/zhaozicheng -maxdepth 3 -iname "*.wdb" 2>/dev/null | head -5
echo "--- visible apps (osascript selftest) ---"
cat > /tmp/s3.scpt <<'EOF'
tell application "System Events" to get name of first app process whose frontmost is true
EOF
sudo launchctl asuser 501 osascript /tmp/s3.scpt 2>&1
