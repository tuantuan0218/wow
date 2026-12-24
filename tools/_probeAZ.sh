echo "===== ????? autounlock ???: osascript ?? loginwindow frontmost ????(TCC). ? autounlock: ????(?3?????????) ====="
pkill -f autounlock.sh
cat > ~/.bin/autounlock.sh <<'SH'
#!/bin/zsh
# ???????????(??,????????????????)
SWIFT=/usr/bin/swift
SCRIPT=/Users/zhaozicheng/.bin/unlock2.swift
while true; do
  shield=$(sudo -n log show --last 10s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -cE "shieldWindowShowing:1")
  if [ "$shield" -gt 0 ]; then
    sleep 2
    $SWIFT "$SCRIPT" 2>/dev/null
  fi
  sleep 3
done
SH
chmod +x ~/.bin/autounlock.sh
launchctl bootout gui/501/local.autounlock 2>/dev/null
launchctl bootstrap gui/501 ~/Library/LaunchAgents/local.autounlock.plist
sleep 2
pgrep -f autounlock.sh | head -1
