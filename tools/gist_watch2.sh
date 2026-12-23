#!/bin/bash
# gist_watch2.sh — ZCode 信箱监听 v2：gh 鉴权读（避开匿名 403 限流）+ 外层自愈
LAST=$(gh api gists/2da1c13df20909426d1d7856ab7f803d --jq '.files.mac.content' 2>/dev/null)
while true; do
  sleep 45
  C=$(gh api gists/2da1c13df20909426d1d7856ab7f803d --jq '.files.mac.content' 2>/dev/null) || { sleep 30; continue; }
  if [ -n "$C" ] && [ "$C" != "$LAST" ]; then
    LAST=$C
    echo "MAC_MSG: $C"
  fi
done
