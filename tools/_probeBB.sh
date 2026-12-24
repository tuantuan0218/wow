echo "===== ????: ?unlock failed: requested by display sleep so sleep the display again?"
echo "===== ?????????! ?????????,???????. ????,????! ====="
echo "===== ???????????????,????????????????? ====="
echo "===== ??: autounlock ??????????????? ====="
pkill -f autounlock.sh
cat > ~/.bin/autounlock.sh <<'SH'
#!/bin/zsh
SWIFT=/usr/bin/swift
SCRIPT=/Users/zhaozicheng/.bin/unlock2.swift
while true; do
  lid=$(ioreg -r -k AppleClamshellState 2>/dev/null | grep -oE "AppleClamshellState.*= (Yes|No)" | grep -oE "(Yes|No)$")
  if [ "$lid" = "No" ]; then
    shield=$(sudo -n log show --last 10s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -cE "shieldWindowShowing:1")
    if [ "$shield" -gt 0 ]; then
      sleep 1
      $SWIFT "$SCRIPT" 2>/dev/null
      sleep 1
      $SWIFT "$SCRIPT" 2>/dev/null
    fi
  fi
  sleep 3
done
SH
chmod +x ~/.bin/autounlock.sh
launchctl bootout gui/501/local.autounlock 2>/dev/null
launchctl bootstrap gui/501 ~/Library/LaunchAgents/local.autounlock.plist
sleep 1
pgrep -f autounlock.sh | head -1
echo "???"
