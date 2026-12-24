echo "=== ScreenSaverEngine ??? ==="
pgrep -fl ScreenSaverEngine || echo NOT_RUNNING
echo "=== ??: ???????? ==="
nohup /System/Library/CoreServices/ScreenSaverEngine.app/Contents/MacOS/ScreenSaverEngine >/dev/null 2>&1 &
sleep 4
pgrep -fl ScreenSaverEngine | head -1 || echo STILL_NOT_RUNNING
sudo -n log show --last 30s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -cE "Placeholder|inform UA locked"
echo "(??=??????; 0=????)"
