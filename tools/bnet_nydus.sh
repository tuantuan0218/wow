#!/bin/bash
set -x
echo '=== setup logs ==='
find ~/Library/Logs /tmp ~/Library/'Application Support' -maxdepth 3 -iname '*battle*' -o -maxdepth 3 -iname '*setup*' 2>/dev/null | head -10
echo '=== nydus probes from mac ==='
for p in 'battlenet' 'Battle.net' 'battle.net' 'app' 'live'; do
  echo "--- $p"
  curl -sL --max-time 20 -o /tmp/nydus_$p.json -w '%{http_code} %{size_download}\n' "https://nydus.battle.net/App/$p/setup/app"
  head -c 400 /tmp/nydus_$p.json 2>/dev/null; echo
done
