#!/bin/bash
# bnet_step2.sh — 解压安装器、去隔离、枚举 CLI 开关
cd ~/Downloads || exit 1
rm -rf /tmp/bnet_setup
mkdir -p /tmp/bnet_setup
unzip -o -q bnet_setup.zip -d /tmp/bnet_setup
echo "-- app found --"
find /tmp/bnet_setup -maxdepth 3 -name '*.app'
APP=$(find /tmp/bnet_setup -maxdepth 3 -name '*.app' | head -1)
if [ -z "$APP" ]; then echo NO_APP_FOUND; exit 2; fi
xattr -dr com.apple.quarantine "$APP" 2>/dev/null
BIN="$APP/Contents/MacOS/Battle.net-Setup"
ls -la "$BIN"
echo "-- flags (lines starting with --) --"
strings "$BIN" | grep -E '^--[a-zA-Z-]+$' | sort -u | head -40
echo "-- flag-ish keywords --"
strings "$BIN" | grep -iE 'installpath|silent|unattended|automation|lang|battlenet://' | head -30
echo "-- Info.plist CFBundleExecutable/Identifier --"
plutil -p "$APP/Contents/Info.plist" | grep -E 'CFBundleExecutable|CFBundleIdentifier|CFBundleShortVersion'
echo "-- done --"
