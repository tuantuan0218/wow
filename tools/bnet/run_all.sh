#!/bin/sh
if ! pgrep -f "bna/Battle.net-Setup" >/dev/null 2>&1; then
  nohup "/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup" --locale=zhCN --region=CN </dev/null >/tmp/setup_fresh.log 2>&1 &
  sleep 3
fi
PID=$(pgrep -f "bna/Battle.net-Setup" | head -1)
echo "SETUP_PID=$PID"
if ! pgrep -f "Agent.9922/Agent.app/Contents/MacOS/Agent" >/dev/null 2>&1; then
  (nohup /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent --locale=zhCN --session=998877661100 </dev/null >/tmp/agent_root.log 2>&1 &)
  sleep 4
fi
/usr/bin/python3 /tmp/ff14.py 53934 "$PID"
echo DONE
