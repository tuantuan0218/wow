#!/bin/bash
# Mac 公网隧道守护 v5（持久版）：pinggy SDK TCP 反连，URL 变化即播报 ntfy
# 路径自定位，兼容 LaunchDaemon(root)/手动运行；不再依赖 /tmp
TOPIC="wowmac-t2s-9k3f"
DIR=$(cd "$(dirname "$0")" && pwd)
RLOG="$DIR/tunnel.log"
notify() { curl -s -m 8 -d "$1" "https://ntfy.sh/$TOPIC" >/dev/null 2>&1; echo "$(date '+%m-%d %H:%M:%S') $1" >> "$RLOG"; }
while true; do
  pkill -f "mac_tunnel_sdk.py" 2>/dev/null
  sleep 1
  python3 "$DIR/mac_tunnel_sdk.py" 2>>"$RLOG" | while IFS= read -r line; do
    case "$line" in
      URLS_CHANGE*)
        URL=$(echo "$line" | awk '{print $NF}')
        H=$(echo "$URL" | sed -E 's#tcp://([^:]+):[0-9]+.*#\1#')
        P=$(echo "$URL" | sed -E 's#.*:([0-9]+)#\1#')
        notify "ALIVE $(date '+%m-%d %H:%M:%S') ssh=$H:$P (vnc: ssh -L 5900:localhost:5900)"
        ;;
      SDK_ERR*)
        notify "TUN_ERR $(date '+%m-%d %H:%M:%S') $(echo "$line" | head -c 90)"
        ;;
    esac
  done
  notify "DOWN $(date '+%m-%d %H:%M:%S') sdk进程退出"
  sleep 10
done