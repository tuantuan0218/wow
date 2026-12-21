#!/bin/bash
set -x
echo '=== proxy state ==='
scutil --proxy
env | grep -i proxy
echo '=== dns ==='
dig +short nydus.battle.net 2>&1 | head -5
echo '=== apple.com 对照 ==='
curl -sS -o /dev/null -w '%{http_code}\n' --max-time 10 https://www.apple.com
echo '=== nydus verbose ==='
curl -sSv --max-time 15 -o /dev/null https://nydus.battle.net/App/Battle.net/setup/app 2>&1 | tail -15
echo '=== crash reports ==='
ls -t ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -i battle | head -5
