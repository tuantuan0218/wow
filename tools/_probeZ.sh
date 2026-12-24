echo "=== ?????(AppleScript ????????,?????). ? CLI ?? ScreenSaverEngine ==="
ls /System/Library/CoreServices/ScreenSaverEngine.app/Contents/MacOS/ 2>/dev/null
/System/Library/CoreServices/ScreenSaverEngine.app/Contents/MacOS/ScreenSaverEngine -background 2>&1 &
sleep 3
pgrep -fl ScreenSaverEngine | head -1
echo "=== ???? ==="
sudo -n log show --last 30s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -cE "Placeholder|inform UA locked"
