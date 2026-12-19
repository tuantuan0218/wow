echo "=== 默认路由 ==="
route -n get default 2>/dev/null | grep -E "interface|gateway"
echo "=== 全部接口 ==="
ifconfig -a | grep -E "^en|inet " | head -20
echo "=== 公网出口 IPv4 ==="
curl -s -4 -m 8 https://api.ipify.org; echo
echo "=== 公网出口 IPv6 ==="
curl -s -6 -m 8 https://api64.ipify.org 2>/dev/null; echo
echo "=== Wi-Fi SSID ==="
sudo -n wdutil info 2>/dev/null | grep -iE "^\s+SSID" | head -2
echo "=== 服务顺序（哪个接口优先） ==="
networksetup -listnetworkserviceorder | head -20