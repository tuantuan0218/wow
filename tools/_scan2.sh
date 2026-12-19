echo "=== 全量扫描（airport -s） ==="
sudo -n /System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -s 2>&1 | head -25
echo ""
echo "=== Wi-Fi 电源重启强制重扫+自动加入 ==="
networksetup -setairportpower en0 off; sleep 3; networksetup -setairportpower en0 on
sleep 25
sudo -n wdutil info 2>/dev/null | grep -iE "^\s+(SSID|BSSID|Channel|Power)" | head -5
echo "=== en0 IP ==="
ipconfig getifaddr en0 2>/dev/null || echo "无"