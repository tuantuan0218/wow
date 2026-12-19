#!/bin/bash
# pinggy 反向隧道守护 v4：钉 IP(139.162.8.164) 抗 DNS 轮询 + 匿名 TCP 反连 + banner 自测 + 状态播报
# 设计要点：macOS 无 GNU timeout；自测对比本地 sshd 与公网口 SSH banner 避免 key 依赖
TOPIC="wowmac-t2s-9k3f"
HOST=a.pinggy.io
RLOG=/tmp/tunnel_v4.log
STATE=down; LASTPORT=""; LASTFAIL=0

notify() { curl -s -m 8 -d "$1" "https://ntfy.sh/$TOPIC" >/dev/null 2>&1; echo "$(date '+%m-%d %H:%M:%S') $1" >> "$RLOG"; }
banner() { nc -G 5 -w 5 "$1" "$2" </dev/null 2>/dev/null | head -1; }

while true; do
  rm -f /tmp/pg.log
  /usr/bin/ssh -p 443 -o StrictHostKeyChecking=no -o ConnectTimeout=8 \
    -o ServerAliveInterval=20 -o ServerAliveCountMax=3 \
    -N -R0:localhost:22 $HOST >/tmp/pg.log 2>&1 &
  SPID=$!
  PORT=""; tries=0
  while [ $tries -lt 15 ]; do
    kill -0 $SPID 2>/dev/null || break
    PORT=$(sed -nE 's/.*Allocated port ([0-9]+).*/\1/p' /tmp/pg.log | head -1)
    [ -n "$PORT" ] && break
    sleep 1; tries=$((tries+1))
  done
  if [ -n "$PORT" ] && kill -0 $SPID 2>/dev/null; then
    LOCAL_B=$(banner 127.0.0.1 22)
    REMOTE_B=$(banner $HOST $PORT)
    if [ -n "$REMOTE_B" ] && [ "$REMOTE_B" = "$LOCAL_B" ]; then
      if [ "$STATE" != "alive" ] || [ "$PORT" != "$LASTPORT" ]; then
        notify "ALIVE $(date '+%m-%d %H:%M:%S') ssh=a.pinggy.io:$PORT (vnc: ssh -L 5900:localhost:5900)"
        STATE=alive; LASTPORT=$PORT
      fi
      wait $SPID
      notify "DOWN $(date '+%m-%d %H:%M:%S') port=$PORT"
      STATE=down; LASTPORT=""
      sleep 5
      continue
    fi
  fi
  kill $SPID 2>/dev/null; wait $SPID 2>/dev/null
  if [ "$STATE" = "down" ]; then
    NOW=$(date +%s)
    if [ $((NOW-LASTFAIL)) -gt 300 ]; then
      notify "ALL_FAIL $(date '+%m-%d %H:%M:%S') 隧道未立:$(tail -1 /tmp/pg.log | head -c 90)"
      LASTFAIL=$NOW
    fi
  fi
  sleep 8
done