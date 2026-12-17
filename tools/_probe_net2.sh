echo "=== 所有接口地址 ==="
ifconfig -a | awk '/^[a-z0-9]+:/{iface=$1} /inet /{print iface, $2}'
echo "=== USB 网络接口（iPhone USB 可能是 en7/en8） ==="
for i in en5 en7 en8 en13 en18; do echo "-- $i: $(ifconfig $i 2>/dev/null | grep -E "inet |status" | tr "\n" " ")"; done
echo "=== 扫描附近 Wi-Fi（含 iPhone/Redmi） ==="
sudo -n /System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport -s 2>/dev/null | grep -iE "iphone|redmi|赵|热点|SSID" | head -10
echo "=== system_profiler 无线摘要 ==="
system_profiler SPAirPortDataType 2>/dev/null | grep -iE "Current Network|SSID|Status|Other Local" | head -12