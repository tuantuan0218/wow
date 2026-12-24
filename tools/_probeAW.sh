echo "===== ????(shieldWindowShowing:1 ??=0)! ?????? ====="
echo "===== ??: ??????? LaunchAgent(GUI????),??????????? ====="
cat > ~/Library/LaunchAgents/local.autounlock.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>local.autounlock</string>
  <key>ProgramArguments</key><array>
    <string>/bin/zsh</string><string>/Users/zhaozicheng/.bin/autounlock.sh</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
EOF
launchctl bootout gui/501/local.autounlock 2>/dev/null
launchctl bootstrap gui/501 ~/Library/LaunchAgents/local.autounlock.plist && echo AGENT_OK
sleep 1
pgrep -fl autounlock.sh | head -1
echo "===== ???? ====="
echo "lidwatch(????): $(pgrep -c -f lidwatch.sh)"
echo "autounlock(????): $(pgrep -c -f autounlock.sh)"
