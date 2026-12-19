#!/bin/bash
# serveo 反向隧道守护 v2：固定候选端口逐个尝试 + ntfy.sh 播报（SSH + VNC 双转发）
TOPIC="wowmac-t2s-9k3f"
SSH_PORTS="21022 22022 23022 24022 25022 26022 27022 28022"
while true; do
  for P in $SSH_PORTS; do
    VP=$((P+1))
    rm -f /tmp/serveo_out.log
    /usr/bin/ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=15 -o ServerAliveCountMax=3 \
      -o ExitOnForwardFailure=yes -N -R ${P}:localhost:22 -R ${VP}:localhost:5900 serveo.net \
      > /tmp/serveo_out.log 2>&1 &
    SPID=$!
    sleep 6
    if kill -0 $SPID 2>/dev/null && ! grep -q "forwarding failed" /tmp/serveo_out.log 2>/dev/null; then
      LINE="ALIVE $(date '+%m-%d %H:%M:%S') ssh=serveo.net:${P} vnc=serveo.net:${VP}"
      echo "$LINE" >> /tmp/serveo_ports.log
      curl -s -d "$LINE" -m 8 "https://ntfy.sh/$TOPIC" >/dev/null 2>&1
      wait $SPID
      break
    fi
    kill $SPID 2>/dev/null
  done
  echo "RETRY $(date '+%m-%d %H:%M:%S')" >> /tmp/serveo_ports.log
  sleep 5
done
