echo "==VDISPLAY_FIX=="
mkdir -p ~/bin
cp /tmp/vdisplay ~/bin/vdisplay 2>/dev/null || true
ls -la ~/bin/vdisplay 2>/dev/null
sed -i '' 's|/tmp/vdisplay|/Users/zhaozicheng/bin/vdisplay|' ~/Library/LaunchAgents/com.local.vdisplay.plist
launchctl bootout gui/501/com.local.vdisplay 2>/dev/null
launchctl bootstrap gui/501 ~/Library/LaunchAgents/com.local.vdisplay.plist && echo BOOTSTRAP_OK
sleep 3
pgrep -fl vdisplay && echo VDISPLAY_ALIVE
system_profiler SPDisplaysDataType 2>/dev/null | grep -E "Resolution|Main" | head -4
echo "==CDN_DIRECT=="
for h in level3.blizzard.com us.cdn.blizzard.com nydus.battle.net blzddist1.a.akamaihd.net; do
  printf "%s: " "$h"
  curl -s -m 8 -o /dev/null -w "%{http_code} %{time_total}s\n" "https://$h/" 2>&1 || echo FAIL
done
echo "==CDN_PROXY=="
for h in level3.blizzard.com us.cdn.blizzard.com nydus.battle.net; do
  printf "%s: " "$h"
  curl -s -m 10 -x http://192.168.1.2:7897 -o /dev/null -w "%{http_code} %{time_total}s\n" "https://$h/" 2>&1 || echo FAIL
done
