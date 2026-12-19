#!/bin/bash
# Mac 切换到手机热点（安全分步）：有线兜底，先连热点验证，断有线由后续步骤单独执行
SSID="赵梓丞的iPhone"
echo "=== 1. 钥匙串取热点密码 ==="
P=$(security find-generic-password -D "AirPort network password" -a "$SSID" -w 2>/dev/null)
if [ -z "$P" ]; then
  security unlock-keychain -p "kl;'" ~/Library/Keychains/login.keychain-db >/dev/null 2>&1
  P=$(security find-generic-password -D "AirPort network password" -a "$SSID" -w 2>/dev/null)
fi
if [ -z "$P" ]; then
  echo "NO_PW_IN_KEYCHAIN"
  echo "=== 尝试直接发起连接（若系统已存凭据可能自动成功） ==="
  networksetup -setairportnetwork en0 "$SSID" 2>&1 | head -2
  sleep 6
  IP=$(ipconfig getifaddr en0 2>/dev/null)
  echo "en0_after=${IP:-NO_IP}"
  exit 0
fi
echo "PW_FOUND len=${#P}"
echo "=== 2. 切 Wi-Fi 到热点（有线仍兜底） ==="
networksetup -setairportnetwork en0 "$SSID" "$P" 2>&1 | head -3
sleep 8
IP=$(ipconfig getifaddr en0 2>/dev/null)
echo "en0_after=${IP:-NO_IP}"
echo "=== 3. 当前 SSID ==="
ipconfig getsummary en0 2>/dev/null | awk '/ SSID :/{print; exit}'
echo "=== 4. 状态判定 ==="
case "$IP" in
  172.20.*|172.16.*|192.168.43.*|192.168.44.*) echo "HOTSPOT_OK";;
  192.168.1.*) echo "STILL_HOME_WIFI";;
  *) echo "UNKNOWN_NET";;
esac
