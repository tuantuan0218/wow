#!/bin/bash
# bnet_step5.sh — 启动安装器并枚举其窗口 UI 树
pkill -9 -f Battle.net-Setup 2>/dev/null
sleep 1
open /tmp/bnet_setup/Battle.net-Setup.app
sleep 8
osascript <<'EOF'
tell application "System Events"
  tell process "Battle.net-Setup"
    set out to ""
    repeat with w in windows
      set out to out & "WINDOW: " & (name of w as text) & " | role=" & (role of w as text) & linefeed
      try
        repeat with e in UI elements of w
          set out to out & "  EL: role=" & (role of e as text) & " | desc=" & (description of e as text) & " | name=" & (name of e as text) & " | val=" & (value of e as text) & linefeed
        end repeat
      on error errm
        set out to out & "  ERR: " & errm & linefeed
      end try
    end repeat
    return out
  end tell
end tell
EOF
