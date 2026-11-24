#!/bin/bash
# 等 aura_reader 检测到角色在线（present 非空）→ 自动跑施法验收
PID=$(tasklist //FI "IMAGENAME eq Wow.exe" 2>/dev/null | grep -oE "[0-9]+" | head -1)
if [ -z "$PID" ]; then echo "游戏未运行"; exit 1; fi
echo "监控角色上线（游戏 PID=$PID）..."
while true; do
  ONLINE=$(python -c "
import json
try:
    d = json.load(open(r'D:\tdsh\wow\tools\aura_data.json'))
    print(1 if d.get('pid') == $PID and (d.get('count') or 0) > 0 else 0)
except Exception:
    print(0)
")
  if [ "$ONLINE" = "1" ]; then
    echo "=== 角色在线！执行施法验收 CastSpellByID(1006) ==="
    python tools/hook_msg_call.py "$PID" 0x7ff7c05b65e0 1006 1 CastSpellByID
    break
  fi
  sleep 10
done
