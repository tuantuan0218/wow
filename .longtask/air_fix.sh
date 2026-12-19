#!/bin/bash
# Air 端 keeper 归一化（异步执行，防 ssh 会话被隧道死亡掐断）
# 关键：用 [k]/[s] 方括号模式防止 pkill 匹配到本脚本自身
echo "BEFORE keepers=$(pgrep -c -f 'tools/mac_tunnel_[k]eeper.sh' 2>/dev/null) sdks=$(pgrep -c -f 'mac_tunnel_[s]dk.py' 2>/dev/null)"
nohup bash -c '
  launchctl bootout gui/$(id -u)/com.wow.air-tunnel 2>/dev/null
  rm -f ~/Library/LaunchAgents/com.wow.air-tunnel.plist
  pkill -f "tools/mac_tunnel_[k]eeper.sh"; sleep 1
  pkill -9 -f "tools/mac_tunnel_[k]eeper.sh" 2>/dev/null
  pkill -f "mac_tunnel_[s]dk.py"; sleep 2
  nohup ~/tools/mac_tunnel_keeper.sh >> ~/tools/keeper.out 2>&1 < /dev/null &
  sleep 5
  echo "AFTER keepers=$(pgrep -c -f "tools/mac_tunnel_[k]eeper.sh" 2>/dev/null) sdks=$(pgrep -c -f "mac_tunnel_[s]dk.py" 2>/dev/null)"
  echo "--- tunnel.log tail:"
  tail -3 ~/tools/tunnel.log
  echo "--- keeper.out SDK_ERR lines:"
  grep -c SDK_ERR ~/tools/tunnel.log 2>/dev/null
' >> ~/tools/fix_normal.log 2>&1 </dev/null &
echo FIRED
