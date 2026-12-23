echo "==LAUNCHAGENT_VDISPLAY=="
mkdir -p ~/Library/LaunchAgents
cat > ~/Library/LaunchAgents/com.local.vdisplay.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.local.vdisplay</string>
  <key>ProgramArguments</key>
  <array>
    <string>/tmp/vdisplay</string>
    <string>--width</string><string>1920</string>
    <string>--height</string><string>1080</string>
    <string>--main</string>
  </array>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/tmp/vdisplay.out</string>
  <key>StandardErrorPath</key><string>/tmp/vdisplay.err</string>
</dict>
</plist>
EOF
launchctl bootout gui/501/com.local.vdisplay 2>/dev/null
launchctl bootstrap gui/501 ~/Library/LaunchAgents/com.local.vdisplay.plist && echo BOOTSTRAP_OK
sleep 3
pgrep -fl vdisplay || echo VDISPLAY_DEAD
echo "==DISPLAYS=="
system_profiler SPDisplaysDataType 2>/dev/null | grep -E "Resolution|Main Display|Display Type" | head -6
echo "==AGENT_NET=="
lsof -p 1341 -i 2>/dev/null | head -8
echo "==RECENT_BIG=="
find /Users/Shared/Battle.net /Users/zhaozicheng/Library/Application\ Support/Battle.net -type f -size +5M -mmin -90 2>/dev/null | head -8
echo "==AGENT_LOGS=="
ls -lt /Users/Shared/Battle.net/Agent/ 2>/dev/null | head -8
find /Users/Shared/Battle.net/Agent -name "*.log" -mmin -90 2>/dev/null | head -5
echo "==AGENT_PROC=="
ps -o pid,etime,%cpu,command -p 1341 2>/dev/null
