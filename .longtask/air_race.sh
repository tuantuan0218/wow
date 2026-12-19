#!/bin/bash
# 抢窗口竞速：3s 轮询 ntfy，新 ALIVE 立即 ssh 注入归一化脚本
SSH=/d/Git/usr/bin/ssh.exe
FIX=/d/tdsh/wow/.longtask/air_fix.sh
TRIED=""
for i in $(seq 1 150); do
  EP=$(curl -s -m 6 "https://ntfy.sh/wowmac-t2s-9k3f/json?poll=1&since=20s" 2>/dev/null | grep '"message":"ALIVE' | grep -oE 'ssh=[^ "]*' | tail -1 | sed 's/^ssh=//')
  if [ -n "$EP" ]; then
    case " $TRIED " in
      *" $EP "* ) ;;
      *)
        TRIED="$TRIED $EP"
        HOST=${EP%%:*}; PORT=${EP##*:}
        echo "[$(date +%H:%M:%S)] try $HOST:$PORT"
        OUT=$("$SSH" -T -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -4 -i ~/.ssh/id_ed25519 -p "$PORT" zhaozicheng@"$HOST" 'bash -s' < "$FIX" 2>&1)
        RC=$?
        echo "[$(date +%H:%M:%S)] rc=$RC out=[$OUT]"
        echo "$OUT" | grep -q FIRED && { echo "=== FIX_FIRED ==="; break; }
        ;;
    esac
  fi
  sleep 3
done
echo RACE_DONE
