#!/bin/bash
# 等 Wow.exe 出现 → 等 120s 启动 → mode-1 帧机制验证（floor 1 参成功路径，用户已授权方向）
while true; do
  PID=$(tasklist //FI "IMAGENAME eq Wow.exe" 2>/dev/null | grep -oE "[0-9]+" | head -1)
  if [ -n "$PID" ]; then
    echo "Wow.exe 出现 PID=$PID，等 120s 启动..."
    sleep 120
    NEWPID=$(tasklist //FI "IMAGENAME eq Wow.exe" 2>/dev/null | grep -oE "[0-9]+" | head -1)
    if [ "$NEWPID" = "$PID" ]; then
      echo "=== mode-1 测试：floor(1006.5) 1 参成功路径 ==="
      python tools/hook_msg_call.py "$PID" 0x7ff7c4345ef0 1006.5 1 floor
      break
    fi
  fi
  sleep 15
done
