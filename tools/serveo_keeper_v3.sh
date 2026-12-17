#!/bin/bash
# serveo 反向隧道守护 v3：候选端口 + 公网回穿自测 + 状态变化播报（ALIVE/DOWN 都报）
# 修复 v2 缺陷：① 假活（6s 未见错就报 ALIVE）→ SSH 回穿自测；② DOWN 不播报；③ 端口切换只留本地
TOPIC="wowmac-t2s-9k3f"
SSH_PORTS="21022 22022 23022 24022 25022 26022 27022 28022 29022 30022"
RLOG=/tmp/serveo_ports.log
STATE="down"; LASTPORT=""; LASTFAIL=0
MACUSER=zhaozicheng

notify() { curl -s -m 8 -d "$1" "https://ntfy.sh/$TOPIC" >/dev/null 2>&1; echo "$(date '+%m-%d %H:%M:%S') $1" >> "$RLOG"; }

tunnel_selftest() {  # $1=远程 SSH 口；通了才算活
  local out
  out=$(timeout 14 /usr/bin/ssh -o BatchMode=yes -o ConnectTimeout=6 \
        -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
        -p "$1" ${MACUSER}@serveo.net 'echo SELFTEST_OK' 2>/dev/null)
  [ "$out" = "SELFTEST_OK" ]
}

vnc_local_up() { lsof -nP -iTCP:5900 -sTCP:LISTEN 2>/dev/null | grep -q .; }

while true; do
  for P in $SSH_PORTS; do
    VP=$((P+1))
    rm -f /tmp/serveo_out.log
    /usr/bin/ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=15 -o ServerAliveCountMax=3 \
      -o ExitOnForwardFailure=yes -N -R ${P}:localhost:22 -R ${VP}:localhost:5900 serveo.net \
      > /tmp/serveo_out.log 2>&1 &
    SPID=$!
    OK=0
    for try in 1 2 3; do
      sleep 4
      kill -0 $SPID 2>/dev/null || break
      tunnel_selftest $P && { OK=1; break; }
    done
    if [ $OK -eq 1 ]; then
      if vnc_local_up; then VADV="vnc=serveo.net:${VP}"; else VADV="vnc=off(仅ssh转发)"; fi
      if [ "$STATE" != "alive" ] || [ "$P" != "$LASTPORT" ]; then
        notify "ALIVE $(date '+%m-%d %H:%M:%S') ssh=serveo.net:${P} $VADV"
        STATE=alive; LASTPORT=$P
      fi
      wait $SPID
      if [ "$STATE" = "alive" ]; then
        notify "DOWN $(date '+%m-%d %H:%M:%S') port=$P"
        STATE=down; LASTPORT=""
      fi
      break
    fi
    kill $SPID 2>/dev/null; wait $SPID 2>/dev/null
  done
  if [ "$STATE" = "down" ]; then
    NOW=$(date +%s)
    if [ $((NOW-LASTFAIL)) -gt 300 ]; then
      notify "ALL_FAIL $(date '+%m-%d %H:%M:%S') 全部候选端口未通"
      LASTFAIL=$NOW
    fi
  fi
  sleep 5
done