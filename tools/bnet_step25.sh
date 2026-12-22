#!/bin/bash
# bnet_step25.sh — 特权残留 + 现成 app + https config
echo "== PrivilegedHelperTools =="
ls -la /Library/PrivilegedHelperTools/ 2>/dev/null
echo "== LaunchDaemons =="
ls /Library/LaunchDaemons/ 2>/dev/null
echo "== sudoers.d =="
ls -la /etc/sudoers.d/ 2>/dev/null; sudo -n -l 2>&1 | head -3
echo "== 磁盘上现成 Battle.net.app =="
find /Applications ~/Applications ~/Downloads ~/Desktop /Users/Shared -maxdepth 3 -iname "Battle.net*.app" 2>/dev/null
mdfind "kMDItemFSName == 'Battle.net.app'" 2>/dev/null | head -5
echo "== https level3.ssl TACT config =="
CC=9710d23d3e98a0472b78f7639f2da290
for u in \
  "https://level3.ssl.blizzard.com/tpr/bnt001/config/$CC" \
  "https://level3.ssl.blizzard.com/tpr/bnt001/tpr/configs/data/$CC" \
  "https://level3.ssl.blizzard.com/tpr/configs/data/$CC"; do
  code=$(curl -sS --max-time 10 -o /tmp/t.txt -w '%{http_code}' "$u" 2>/dev/null)
  size=$(stat -f%z /tmp/t.txt 2>/dev/null)
  echo "$code $size $u"
  [ "$code" = "200" ] && { head -c 600 /tmp/t.txt; break; }
done
