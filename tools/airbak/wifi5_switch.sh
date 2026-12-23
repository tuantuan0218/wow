#!/bin/sh
# wifi5_switch.sh — 艾尔 5GHz 切换实验（带 LAN 校验与自动回退）
L=/tmp/wifi5.log
{
echo "start $(date)"
CUR=$(networksetup -getairportnetwork en0 | sed 's/.*: //')
echo "cur_report=$CUR"
CAND="MSI-VIP5G CU_xEe9_5G CMCC-66668888"
for s in $CAND; do
  PW=$(sudo -n security find-generic-password -D "AirPort network password" -l "$s" -w 2>/dev/null)
  if [ -z "$PW" ]; then echo "skip(无钥匙): $s"; continue; fi
  echo "joining: $s"
  networksetup -setairportnetwork en0 "$s" "$PW"
  sleep 12
  A=$(networksetup -getairportnetwork en0)
  echo "assoc_report=$A"
  case "$A" in
    *"$s"*)
      if ping -c 2 -t 3 192.168.1.2 > /dev/null 2>&1; then
        IP=$(ipconfig getifaddr en0)
        R=$(system_profiler SPAirPortDataType 2>/dev/null | grep -E "Transmit Rate|Channel" | head -2)
        echo "LAN_OK joined=$s ip=$IP $R"
        if echo "$R" | grep -q "5GHz"; then echo "FIVE_G_SUCCESS"; break; fi
      else
        echo "join $s 成功但无 LAN，回退"
      fi
      ;;
  esac
done
# 终态回退：确保回到 CMCC（重关联重置速率协商）
A=$(networksetup -getairportnetwork en0)
case "$A" in
  *CMCC*) echo "已在 CMCC" ;;
  *)
    PW=$(sudo -n security find-generic-password -D "AirPort network password" -l "CMCC-66668888" -w 2>/dev/null)
    if [ -n "$PW" ]; then
      networksetup -setairportnetwork en0 CMCC-66668888 "$PW"
      sleep 10
      echo "fallback_assoc=$(networksetup -getairportnetwork en0)"
      ping -c 2 -t 3 192.168.1.2 > /dev/null 2>&1 && echo "FALLBACK_LAN_OK" || echo "FALLBACK_LAN_FAIL"
    else
      echo "FALLBACK_NO_PW"
    fi
    ;;
esac
echo "end $(date)"
} >> $L 2>&1
