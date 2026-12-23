#!/bin/bash
echo ===PROC===
pgrep -fl 'Battle.net' | head -8
echo ===RELAUNCH===
open -a "/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app" --args --installpath="/Applications/Battle.net.app" && echo OPEN_OK
for i in 1 2 3 4 5 6; do
  sleep 5
  N=$(pgrep -f 'Battle.net-Setup' | wc -l | tr -d ' ')
  L=$(ls -t /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-*.log 2>/dev/null | head -1)
  SZ=$(wc -l < "$L" 2>/dev/null | tr -d ' ')
  echo "t=$((i*5))s setup_procs=$N log_lines=$SZ ($L)"
done
echo ===TAIL===
tail -6 "$(ls -t /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-*.log | head -1)" | cut -c1-200
echo ===DONE===
