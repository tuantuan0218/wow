echo "=== ????? ==="
sudo -n pmset lock 0 2>&1; echo "rc=$?"
echo "=== macOS 26 ????????: find require password ==="
defaults read com.apple.screensaver 2>/dev/null
sudo -n defaults read /Library/Preferences/com.apple.screensaver 2>/dev/null | head -20
