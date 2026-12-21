#!/bin/bash
set -x
ls /Applications/UURemote.app/Contents/MacOS/
echo '--- helpers/CLI'
find /Applications/UURemote.app -maxdepth 3 -name '*cli*' -o -maxdepth 3 -name '*tool*' -o -maxdepth 3 -name '*helper*' 2>/dev/null | head
echo '--- configs'
ls ~/Library/'Application Support' 2>/dev/null | grep -iE 'uu|remote|netease'
ls /Library/'Application Support' 2>/dev/null | grep -iE 'uu|remote|netease'
echo '--- UURemote running'
pgrep -fl -i UURemote | head -5
