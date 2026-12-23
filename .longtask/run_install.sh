#!/bin/sh
P="/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent"
pgrep -f "Agent.9922/Agent.app/Contents/MacOS/Agent" >/dev/null 2>&1
if [ $? -ne 0 ]; then
  nohup "$P" >/tmp/agent_out.log 2>&1 &
  sleep 2
fi
PORT=$(lsof -nP -iTCP -sTCP:LISTEN 2>/dev/null | grep "Agent" | grep 127.0.0.1 | head -1 | sed "s/.*127.0.0.1:\([0-9]*\).*/\1/")
echo "PORT=$PORT"
if [ -n "$PORT" ]; then
  /usr/bin/python3 /tmp/ff10.py "$PORT"
else
  echo NO_PORT
  tail -3 /tmp/agent_out.log 2>/dev/null
fi
