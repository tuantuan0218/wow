#!/bin/bash
# bore 反向隧道守护 v3：单条 SSH 隧道（VNC 走 SSH 内部转发），ntfy 播报
TOPIC="wowmac-t2s-9k3f"
BORE="$HOME/bore-bin/bore"
cd "$HOME/bore-bin" || exit 1
LASTPORT=""
while true; do
  $BORE local 22 --to bore.pub > /tmp/bore_ssh.log 2>&1 &
  B1=$!
  sleep 5
  PS=$(grep -oE "bore.pub:[0-9]+" /tmp/bore_ssh.log | head -1)
  if [ -n "$PS" ] && kill -0 $B1 2>/dev/null; then
    if [ "$PS" != "$LASTPORT" ]; then
      LINE="ALIVE $(date '+%m-%d %H:%M:%S') ssh=$PS (vnc经ssh转发)"
      echo "$LINE" >> "$HOME/bore-bin/bore.log"
      curl -s -d "$LINE" -m 8 "https://ntfy.sh/$TOPIC" >/dev/null 2>&1
      LASTPORT="$PS"
    fi
    wait $B1
  else
    echo "BORE_FAIL $(date '+%m-%d %H:%M:%S') [$PS]" >> "$HOME/bore-bin/bore.log"
    kill $B1 2>/dev/null
    wait $B1 2>/dev/null
    sleep 5
  fi
done
