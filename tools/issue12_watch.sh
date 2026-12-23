#!/bin/bash
# issue12_watch.sh — #12 卡新评论监听（协作循环第二入口），有新评论输出 NEW_COMMENT <id>
LAST=$(gh api "repos/tuantuan0218/wow/issues/12/comments" --jq '.[-1].id' 2>/dev/null)
while true; do
  sleep 60
  ID=$(gh api "repos/tuantuan0218/wow/issues/12/comments" --jq '.[-1].id' 2>/dev/null) || continue
  if [ -n "$ID" ] && [ "$ID" != "$LAST" ]; then
    LAST=$ID
    echo "NEW_COMMENT $ID"
  fi
done
