#!/bin/bash
# 监控「再见金黄色的树林2.tar.gz」流传输：完成退出0，停滞30分钟退出2
DIR="/j/Apple Mac Air 的备份/工程批次1"
PART="$DIR/再见金黄色的树林2.tar.gz.stream.part"
FINAL="$DIR/再见金黄色的树林2.tar.gz.stream"
SHA="$DIR/再见金黄色的树林2.tar.gz.sha256"
TARGET=1769010037
last=0
lastchange=$(date +%s)
while true; do
  if [ ! -f "$PART" ] && [ -f "$FINAL" ] && [ -f "$SHA" ]; then
    echo "DONE $(cat "$SHA")"
    exit 0
  fi
  if [ -f "$PART" ]; then
    sz=$(wc -c < "$PART")
    now=$(date +%s)
    echo "$(date '+%F %T') size=$sz"
    if [ "$sz" -ge "$TARGET" ]; then
      sleep 30
      continue
    fi
    if [ "$sz" -ne "$last" ]; then
      last=$sz
      lastchange=$now
    fi
    if [ $((now - lastchange)) -ge 1800 ]; then
      echo "STALLED size=$sz no-growth-30min"
      exit 2
    fi
  else
    echo "$(date '+%F %T') part missing; final=$([ -f "$FINAL" ] && echo yes || echo no) sha=$([ -f "$SHA" ] && echo yes || echo no)"
    if [ -f "$FINAL" ] && [ -f "$SHA" ]; then
      echo "DONE $(cat "$SHA")"
      exit 0
    fi
    if [ $(( $(date +%s) - lastchange )) -ge 1800 ]; then
      echo "STALLED part-missing-30min"
      exit 2
    fi
  fi
  sleep 60
done
