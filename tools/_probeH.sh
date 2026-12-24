echo "=== ??? pmset ???? lock ?(?? pmset ????) ==="
sudo -n defaults write /Library/Preferences/com.apple.PowerManagement.plist LockOnDisplaySleep -bool false 2>&1
echo "=== ?????: PM ???? LockOnDisplaySleep ==="
sudo -n defaults read /Library/Preferences/com.apple.PowerManagement.plist 2>/dev/null | grep -iE "lock" | head -5
echo "=== ???????? PM ? ==="
sudo -n defaults read /Library/Preferences/SystemConfiguration/com.apple.PowerManagement.plist 2>/dev/null | grep -iE "lock" | head -5
