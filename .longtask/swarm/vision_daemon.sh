#!/bin/bash
# vision_daemon.sh — eye daemon, MUST be spawned by ZCode (bash) so screencapture inherits TCC
# commands via /tmp/vision.cmd ; results: /tmp/vision.png /tmp/vision.txt /tmp/vision.status
CMD=/tmp/vision.cmd
now_ms() { python3 -c 'import time;print(int(time.time()*1000))'; }
while true; do
  if [ -f "$CMD" ]; then
    C=$(head -c 200 "$CMD" 2>/dev/null | tr -d '\r\n')
    rm -f "$CMD"
    T0=$(now_ms)
    RC=2
    case "$C" in
      shot)
        screencapture -x /tmp/vision.png 2>/tmp/vision.err; RC=$?
        ;;
      shotocr)
        screencapture -x /tmp/vision.png 2>/tmp/vision.err && \
          /usr/bin/swift /tmp/ocr.swift /tmp/vision.png > /tmp/vision.txt 2>>/tmp/vision.err
        RC=$?
        ;;
      ping)
        RC=0
        ;;
      *)
        echo "unknown cmd: $C" > /tmp/vision.err
        ;;
    esac
    T1=$(now_ms)
    BZ=$(stat -f%z /tmp/vision.png 2>/dev/null || echo 0)
    printf '{"cmd":"%s","rc":%s,"ms":%s,"bytes":%s,"at":"%s"}\n' "$C" "$RC" "$((T1-T0))" "$BZ" "$(date -u +%H:%M:%S)" > /tmp/vision.status
  fi
  sleep 0.3
done
