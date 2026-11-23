#!/bin/bash
# 等 Wow.exe 出现 → 等 90s 启动 → 自动跑 mode-1 strfind 测试
while true; do
  PID=$(tasklist //FI "IMAGENAME eq Wow.exe" 2>/dev/null | grep -oE "[0-9]+" | head -1)
  if [ -n "$PID" ]; then
    echo "Wow.exe 出现 PID=$PID，等 90s 启动..."
    sleep 90
    NEWPID=$(tasklist //FI "IMAGENAME eq Wow.exe" 2>/dev/null | grep -oE "[0-9]+" | head -1)
    if [ "$NEWPID" = "$PID" ]; then
      echo "=== 跑 mode-1 测试（strfind 闭包修复版）==="
      python tools/hook_msg_call.py "$PID" 0x7ff7c4348b10 1006 1 strfind
      break
    fi
  fi
  sleep 15
done
