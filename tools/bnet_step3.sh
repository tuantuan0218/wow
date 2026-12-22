#!/bin/bash
# bnet_step3.sh — 带参启动安装器并观察是否自动推进
BIN=/tmp/bnet_setup/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup
pkill -f Battle.net-Setup 2>/dev/null
sleep 1
nohup "$BIN" --installpath=/Applications --lang=zhCN >/tmp/bnet_setup_out.log 2>&1 &
echo "launched pid=$!"
sleep 25
echo "-- process --"
pgrep -fl -i battle | head
echo "-- stdout/stderr tail --"
tail -20 /tmp/bnet_setup_out.log 2>/dev/null
echo "-- /Applications --"
ls -d /Applications/Battle* 2>/dev/null || echo NOT_IN_APPLICATIONS
echo "-- app support --"
du -sh "$HOME/Library/Application Support/Battle.net" 2>/dev/null || echo NO_APPSUP
ls "$HOME/Library/Application Support/Battle.net" 2>/dev/null | head
echo "-- network conns of setup --"
lsof -p "$(pgrep -f Battle.net-Setup | head -1)" 2>/dev/null | grep -E 'TCP|UDP' | head -5
