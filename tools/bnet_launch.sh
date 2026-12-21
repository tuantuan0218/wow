#!/bin/bash
# bnet_launch.sh — 解压并启动 Battle.net 引导安装器
set -x
cd ~/Downloads || exit 1
rm -rf /tmp/bnet_setup && mkdir -p /tmp/bnet_setup
unzip -o -q bnet_setup.zip -d /tmp/bnet_setup
find /tmp/bnet_setup -maxdepth 3 -name "*.app" | head -5
APP=$(find /tmp/bnet_setup -maxdepth 3 -name "*.app" | head -1)
[ -z "$APP" ] && { echo NO_APP_FOUND; exit 2; }
xattr -dr com.apple.quarantine "$APP" 2>/dev/null
open "$APP" && echo OPENED: "$APP"
sleep 20
pgrep -fl -i "battle" | head -10
ls -d /Applications/Battle*.app 2>/dev/null || echo NOT_YET_IN_APPLICATIONS
