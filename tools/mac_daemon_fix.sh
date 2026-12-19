#!/bin/bash
# LaunchDaemon 补装（LAN 执行）：plist 带 PYTHONPATH/HOME 指向用户环境，防 root 导入失败
set -x
DIR="/Library/Application Support/wowtunnel"
echo "=== 现状检查 ==="
sudo -n launchctl print system/com.wow.tunnel 2>&1 | head -3 || true
ls -la "$DIR" 2>/dev/null | head -6
echo "=== 重写 plist（带 PYTHONPATH/HOME） ==="
sudo -n tee /Library/LaunchDaemons/com.wow.tunnel.plist >/dev/null <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.wow.tunnel</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>/Library/Application Support/wowtunnel/mac_tunnel_keeper.sh</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin</string>
    <key>HOME</key><string>/Users/zhaozicheng</string>
    <key>PYTHONPATH</key><string>/Users/zhaozicheng/Library/Python/3.9/lib/python/site-packages</string>
  </dict>
  <key>StandardOutPath</key><string>/Library/Application Support/wowtunnel/launchd.out.log</string>
  <key>StandardErrorPath</key><string>/Library/Application Support/wowtunnel/launchd.err.log</string>
</dict></plist>
PLIST
echo "=== 停旧守护（LAN 下安全） ==="
sudo -n pkill -f "mac_tunnel_keeper" 2>/dev/null
sudo -n pkill -f "pg_sdk2.py" 2>/dev/null
sleep 2
echo "=== 加载并 kick ==="
sudo -n launchctl bootout system/com.wow.tunnel 2>/dev/null
sudo -n launchctl bootstrap system /Library/LaunchDaemons/com.wow.tunnel.plist 2>&1
sudo -n launchctl kickstart -k system/com.wow.tunnel 2>&1
sleep 30
echo "=== 服务状态 ==="
sudo -n launchctl print system/com.wow.tunnel 2>&1 | grep -E "state|pid = " | head -4
echo "=== 隧道日志 ==="
tail -6 "$DIR/tunnel.log" 2>/dev/null