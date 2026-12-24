echo "=== ????? LocalAuthentication(?? authd): LA ????? ==="
sudo -n ls /System/Library/CoreServices/SystemPolicyLoginUI* 2>/dev/null
echo "=== ?????(??????): AskForPasswordAfterSleep ? com.apple.screensaver ? ByHost ==="
defaults -currentHost read com.apple.screensaver askForPassword 2>/dev/null
echo "=== ????????? ==="
ls ~/Library/Preferences/ByHost/com.apple.screensaver.* 2>/dev/null
cat ~/Library/Preferences/ByHost/com.apple.screensaver.*.plist 2>/dev/null | strings | grep -iE "ask|password|lock" | head -5
