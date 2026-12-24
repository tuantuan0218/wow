echo "=== ????: ???????????? ==="
sudo -n log show --last 1m --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "enqueueLockScreen|Placeholder|shieldWindow" | head -5
echo "(?=??????=????)"
echo "=== LockOnDisplaySleep ?? ==="
sudo -n defaults read /Library/Preferences/com.apple.PowerManagement.plist 2>/dev/null | grep -i lock
