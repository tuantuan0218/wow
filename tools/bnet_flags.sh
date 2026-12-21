#!/bin/bash
# bnet_flags.sh — 找 Battle.net-Setup 的命令行开关
set -x
BIN=/tmp/bnet_setup/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup
strings "$BIN" | grep -iE '^--[a-z-]+$' | sort -u | head -40
echo '=== flag-like in strings ==='
strings "$BIN" | grep -iE 'installpath|--silent|unattended|automation|cli|commandline|arg' | head -30
echo '=== Info.plist ==='
plutil -p /tmp/bnet_setup/Battle.net-Setup.app/Contents/Info.plist | head -30
echo '=== bundle 内其他资源 ==='
ls /tmp/bnet_setup/Battle.net-Setup.app/Contents/
ls /tmp/bnet_setup/Battle.net-Setup.app/Contents/Resources/ 2>/dev/null | head -20
