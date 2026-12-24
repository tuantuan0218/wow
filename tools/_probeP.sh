echo "=== reason 9 ????,????? ==="
sudo -n log show --last 20m --style compact --predicate "process == \"loginwindow\" AND eventMessage CONTAINS \"reason: 9\"" 2>/dev/null | head -2
echo "=== reason:9 ?????????? ==="
sudo -n log show --last 20m --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "reason: 9" | head -1
echo "=== ? loginwindow ???? readUseDefaultScreenLockUI ???? ==="
strings /System/Library/CoreServices/loginwindow.app/Contents/MacOS/loginwindow 2>/dev/null | grep -iE "^Use.*Lock|Lock.*UI$|DisableScreenLock|ScreenLock" | sort -u | head -10
