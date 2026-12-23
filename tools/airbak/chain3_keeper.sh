#!/bin/sh
# chain3_keeper.sh — 艾尔侧 chain3 看守助手：check / start / restart
S=/Users/zhaozicheng/.air_backup_staging
case "$1" in
check)
  P=$(ps ax | grep 'airbak_chain3.sh' | grep -v grep | grep -v caffeinate | awk '{print $1}' | tr '\n' ' ')
  N=0; for p in $P; do N=$((N+1)); done
  echo "COUNT=$N PIDS=$P"
  echo "DONE=$(ls $S/*.done 2>/dev/null | wc -l | tr -d ' ')"
  echo "LOGTAIL=$(tail -n 2 $S/airbak_chain3.log | tr '\n' '|')"
  ;;
start)
  cd $S
  nohup sh $S/airbak_chain3.sh > $S/airbak_chain3.nohup 2>&1
  sleep 2
  echo STARTED
  ps ax | grep 'airbak_chain3.sh' | grep -v grep | grep -v caffeinate
  ;;
restart)
  ps ax | grep -E 'airbak_chain3\.sh|b[0-9]_[0-9]+\.bin' | grep -v grep | awk '{print $1}' | while read p; do kill -9 $p 2>/dev/null; done
  sleep 2
  cd $S
  nohup sh $S/airbak_chain3.sh > $S/airbak_chain3.nohup 2>&1
  sleep 2
  echo RESTARTED
  ps ax | grep 'airbak_chain3.sh' | grep -v grep | grep -v caffeinate
  ;;
esac
