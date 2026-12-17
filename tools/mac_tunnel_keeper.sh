#!/bin/bash
# Mac 公网隧道守护 v5：pinggy SDK TCP 反连，URL 变化即播报 ntfy（ALIVE/DOWN/TUN_ERR）
TOPIC="wowmac-t2s-9k3f"
RLOG=/tmp/tunnel_v5.log
notify() { curl -s -m 8 -d "$1" "https://ntfy.sh/$TOPIC" >/dev/null 2>&1; echo "$(date '+%m-%d %H:%M:%S') $1" >> "$RLOG"; }
while true; do
  pkill -f "pg_sdk2.py" 2>/dev/null
  sleep 1
  python3 /tmp/pg_sdk2.py 2>>"$RLOG" | while IFS= read -r line; do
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