echo "=== ?????: DisableScreenLockImmediate(?????). ??? ==="
sudo -n defaults write /Library/Preferences/com.apple.loginwindow DisableScreenLockImmediate -bool true 2>&1
echo "=== ??? _screenlockUI ????: ? CGSession ???????? ==="
echo "=== ??: ???? ==="
sudo -n pmset displaysleepnow
sleep 3
caffeinate -u -t 2 2>/dev/null
sleep 3
sudo -n log show --last 15s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "enqueueLockScreenRequest|Placeholder|shieldWindowRaised|inform UA locked" | head -4
echo "=== (?=???????) ==="
