echo "=== ????: ????UI?,???????????? ==="
echo "???: LWDisplayWillSleep -> enqueueLockScreenRequest reason:5 -> shieldWindow"
echo "=== reason ??? 5 = kDisplaySleep. ? macOS 26 ??????? ==="
sudo -n log show --last 20m --style compact --predicate "process == \"loginwindow\" AND eventMessage CONTAINS \"reason\"" 2>/dev/null | grep -oE "reason: [0-9]+" | sort | uniq -c
echo "=== ????: ??? lidwatch ?? pmset displaysleepnow. ??????: lidwatch ???????? ???????? ==="
echo "=== ? mac ?????????: ?? LWScreenLock ??UI ==="
sudo -n defaults write /Library/Preferences/com.apple.loginwindow UseScreenLockUI -bool false 2>&1
sudo -n defaults write /Library/Preferences/com.apple.loginwindow ScreenLockUseDefaultUI -bool false 2>&1
sudo -n defaults write /Library/Preferences/com.apple.loginwindow DisableScreenLockRequests -bool true 2>&1
sudo -n defaults write /Library/Preferences/com.apple.loginwindow DisableFDEAutoLogin -bool false 2>&1
echo "=== ?????????? ==="
sudo -n pmset displaysleepnow
sleep 2
caffeinate -u -t 2 2>/dev/null
sleep 2
sudo -n log show --last 15s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "enqueueLockScreenRequest|Placeholder|shieldWindowRaised|inform UA locked" | head -4
echo "=== (?=??) ==="
