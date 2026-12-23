#!/bin/bash
# ntfy_air_watch.sh — 艾尔出站 ALIVE 播报监听（协作循环第三入口）
while true; do
  sleep 30
  curl -s "https://ntfy.sh/wowmac-t2s-9k3f/json?poll=1&since=45s" 2>/dev/null | \
    grep -E '"title":"(MAC|AIR)' | grep -v WIN_TUN_ALIVE && echo NEW_ALIVE
done
