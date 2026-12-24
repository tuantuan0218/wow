echo "=== ???: ??????????(???????????) ==="
sudo -n defaults write /Library/Preferences/com.apple.loginwindow DisableScreenLock -bool true
sudo -n defaults write /Library/Preferences/com.apple.loginwindow showInputMenu -bool false
echo "=== ??????? ==="
sudo -n defaults read /Library/Preferences/com.apple.PowerManagement.plist | grep -i lock
sudo -n defaults read /Library/Preferences/com.apple.loginwindow | grep -iE "DisableScreenLock|SiAutoLogin|autoLogin"
defaults read com.apple.screensaver askForPassword
sudo -n security authorizationdb read system.login.screensaver 2>/dev/null | grep -A2 "key>rule" | tail -1
