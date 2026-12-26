#!/bin/bash
# diag_tree.sh — ancestry + sandbox + screencapture probe + spawn persistent client
OUT=/tmp/diag_tree.txt
{
  echo "== ancestors =="
  P=$$
  for i in 1 2 3 4 5 6 7 8; do
    LINE=$(ps -p $P -o pid=,ppid=,ucomm= 2>/dev/null)
    [ -z "$LINE" ] && break
    CMD=$(ps -p $P -o command= 2>/dev/null | cut -c1-140)
    echo "$LINE | $CMD"
    P=$(echo "$LINE" | awk '{print $2}')
    [ -z "$P" ] && break
    [ "$P" -le 1 ] 2>/dev/null && break
  done
  echo "== env sandbox markers =="
  env | grep -i -E 'sandbox|seatbelt|zcode' | cut -c1-140
  echo "== screencapture foreground =="
  screencapture -x /tmp/agent_spawn_cap2.png
  echo "sc_rc=$?"
  ls -la /tmp/agent_spawn_cap2.png 2>&1 | cut -c1-120
  echo "== spawn persistent client (parent=me) =="
  ELECTRON_RUN_AS_NODE=1 /Applications/ZCode.app/Contents/MacOS/ZCode /tmp/eye_client2.js >/tmp/eye2_node.log 2>&1 &
  CPID=$!
  echo "client_pid=$CPID my_pid=$$"
  sleep 8
  if kill -0 $CPID 2>/dev/null; then echo "client alive after 8s: yes"; else echo "client alive after 8s: NO"; fi
  echo DONE
} > "$OUT" 2>&1
