#!/bin/bash
echo ===PROCS===
pgrep -f 'Battle.net.app/Contents/MacOS/Battle.net' | wc -l | tr -d ' ' | xargs echo BN_MAIN=
pgrep -f 'CEF Helper' | wc -l | tr -d ' ' | xargs echo CEF_HELPER=
pgrep -f 'Agent.9922' | wc -l | tr -d ' ' | xargs echo AGENT=
echo ===VERSIONS===
ls -la /Users/zhaozicheng/Library/Application\ Support/Battle.net/Versions/ 2>/dev/null || echo NO_USER_VERSIONS
du -sh /Users/zhaozicheng/Library/Application\ Support/Battle.net/Versions/Battle.net.18141 2>/dev/null
echo ===APP===
ls -la /Applications/Battle.net.app/Contents/MacOS/ 2>/dev/null
echo ===AGENT_STATE===
PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "agent_port=$PORT"
curl -s -m 3 "http://127.0.0.1:$PORT/agent" | head -c 400
echo
echo ===CRASH_NEW===
ls -lt /Users/Shared/Battle.net/Setup/bna/Errors/ 2>/dev/null | head -3
echo ===DONE===
