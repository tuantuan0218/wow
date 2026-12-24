echo "=== ???? UI ???: readUseDefaultScreenLockUI(01:13?????) ==="
sudo -n log show --last 15m --style compact --predicate "process == \"loginwindow\" AND eventMessage CONTAINS \"readUseDefaultScreenLockUI\"" 2>/dev/null | tail -2
echo "=== ????? preferences ????: ??? ==="
sudo -n defaults read /Library/Preferences/com.apple.loginwindow 2>/dev/null
