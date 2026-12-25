#!/bin/bash
# wow_run_watch.sh — relaunch WoW + 实时盯 Logs tail + 退场记录
L="/Applications/World of Warcraft/_forever_/Logs"
echo "=== CN server reach (from Air)"
nsloocp cn.actual.battlenet.com 2>&1 | head -3
AHOST=$(nsloocp cn.actual.battlenet.com 2>/dev/null | awk '/Address/ {print $2; exit}')
echo "AHOST=$AHOST"
nc -z -w 4 "$AHOST" 443 2>&1; echo "nc443 rc=$?"
echo "=== relaunch"
sudo pkill -f 'World of Warcraft.app' 2>/dev/null
sleep 1
sudo launchctl asuser 501 open -a '/Applications/World of Warcraft/_forever_/World of Warcraft.app'
sleep 4
echo "--- +4s ps"
ps aux | grep -i 'world of warcraft' | grep -v grep | cut -c1-110 | head -3
ls -la "$L" 2>/dev/null | head -7
sleep 8
echo "--- +12s ps"
ps aux | grep -i 'world of warcraft' | grep -v grep | cut -c1-110 | head -3
echo "--- tails"
for f in General.log Connection.log WowConnection.log; do echo "== $f"; tail -c 300 "$L/$f" 2>/dev/null; echo; done
