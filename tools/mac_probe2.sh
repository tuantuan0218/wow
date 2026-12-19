#!/bin/bash
# Mac 排查脚本 v2：Tailscale 重启抓屏 + relay 公网端点 + brew 源可达性
osascript -e 'quit app "Tailscale"' 2>/dev/null
sleep 2
open -a Tailscale
sleep 9
screencapture -x /tmp/ts3.png
echo "=== relay hosts ==="
grep -hoE 'https?://[^"'"'"' ]+' /Users/zhaozicheng/free-relay-hub/src/config.js /Users/zhaozicheng/th-relay/server.mjs /Users/zhaozicheng/oc-relay/server.mjs 2>/dev/null | grep -vE "localhost|127.0.0.1|example" | sort -u | head -8
echo "=== brew 源可达 ==="
curl -s -o /dev/null -w "rawgh:%{http_code} " --noproxy "*" -m 8 https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh
curl -s -o /dev/null -w "ghcr:%{http_code} " --noproxy "*" -m 8 https://ghcr.io/v2/
curl -s -o /dev/null -w "objectsgh:%{http_code}\n" --noproxy "*" -m 8 https://objects.githubusercontent.com/
echo "=== tailscale.com 可达 ==="
curl -s -o /dev/null -w "tscom:%{http_code}\n" --noproxy "*" -m 8 https://tailscale.com/install.sh
echo "SCRIPT_DONE"
