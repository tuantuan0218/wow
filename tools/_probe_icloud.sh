echo "=== Mac Apple ID ==="
defaults read ~/Library/Preferences/MobileMeAccounts 2>/dev/null | grep -E "AccountID|displayName" | head -4
echo "=== 蓝牙开关 ==="
sudo -n defaults read /Library/Preferences/com.apple.Bluetooth ControllerPowerState 2>/dev/null
echo "=== Handoff/接力 ==="
defaults read com.apple.MobileMeAccounts 2>/dev/null | head -3
ls ~/Library/Preferences/ | grep -iE "handoff|continuity|MobileMe" 
echo "=== AirPort 自动加入热点相关 ==="
defaults read com.apple.wifi 2>/dev/null | head -20
echo "=== iPhone USB 接口当前 ==="
ifconfig en7 en8 2>/dev/null | grep -E "^en|status"
echo "=== iCloud 账号名 ==="
dscl . -list /Users UniqueID | head -3