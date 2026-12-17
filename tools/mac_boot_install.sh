#!/bin/bash
# Mac 隧道持久化安装：/Library/Application Support/wowtunnel + LaunchDaemon(开机自启/KeepAlive)
set -x
echo "=== FileVault 状态(决定能否安全 reboot) ==="
fdesetup status 2>&1 | head -2
echo "=== 自动登录 ==="
defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser 2>&1 | head -1
DIR="/Library/Application Support/wowtunnel"
echo "=== 持久目录 ==="
sudo -n mkdir -p "$DIR"
sudo -n cp /tmp/pg_sdk2.py "$DIR/pg_sdk2.py"
sudo -n cp /tmp/mac_tunnel_keeper.sh "$DIR/mac_tunnel_keeper.sh"
sudo -n chmod 755 "$DIR/mac_tunnel_keeper.sh"
echo "=== root 环境 pinggy（系统 python） ==="
sudo -n python3 -m pip install -q -i https://pypi.tuna.tsinghua.edu.cn/simple pinggy 2>&1 | tail -2
sudo -n python3 -c "import pinggy; print('root import OK:', pinggy.__file__)" 2>&1 | tail -1
echo "=== LaunchDaemon plist ==="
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
  <dict><key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin</string></dict>
  <key>StandardOutPath</key><string>/Library/Application Support/wowtunnel/launchd.out.log</string>
  <key>StandardErrorPath</key><string>/Library/Application Support/wowtunnel/launchd.err.log</string>
</dict></plist>
PLIST
echo "=== 停旧的用户级 nohup 守护 ==="
pkill -f "mac_tunnel_keeper" 2>/dev/null
pkill -f "pg_sdk2.py" 2>/dev/null
sleep 2
echo "=== 加载 LaunchDaemon ==="
sudo -n launchctl bootout system/com.wow.tunnel 2>/dev/null
sudo -n launchctl bootstrap system /Library/LaunchDaemons/com.wow.tunnel.plist 2>&1
sudo -n launchctl kickstart -k system/com.wow.tunnel 2>&1
sleep 28
echo "=== 服务状态 ==="
sudo -n launchctl print system/com.wow.tunnel 2>&1 | grep -E "state|pid" | head -4
echo "=== 隧道日志(新) ==="
tail -6 "$DIR/tunnel.log" 2>/dev/null