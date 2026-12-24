echo "=== ? AppleScript ???(????? displaysleep ???) ==="
osascript -e "tell application \"System Events\" to start current screen saver" 2>&1
sleep 2
echo "=== ??: ?????? ?????? ==="
pgrep -fl ScreenSaverEngine | head -1
sudo -n log show --last 20s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -cE "Placeholder|inform UA locked"
echo "(0=???????????!)"
