#!/bin/bash
# bnet_step6.sh — 调试：进程/窗口/整树枚举
pgrep -fl -i battle
osascript <<'EOF'
tell application "System Events"
  set out to ""
  repeat with p in (every application process whose name contains "Battle")
    set out to out & "PROC: " & (name of p as text) & " frontmost=" & (frontmost of p as text) & linefeed
    set wc to count of windows of p
    set out to out & "  windows=" & (wc as text) & linefeed
    try
      set frontmost of p to true
    end try
    delay 1
    repeat with w in windows of p
      set out to out & "  WIN: " & (name of w as text) & " subrole=" & (subrole of w as text) & linefeed
      try
        set ec to entire contents of w
        set out to out & "  elements=" & ((count of ec) as text) & linefeed
        repeat with e in ec
          try
            set out to out & "    " & (role of e as text) & " | " & (subrole of e as text) & " | name=" & (name of e as text) & " | desc=" & (description of e as text) & " | val=" & (value of e as text) & " | pos=" & ((position of e) as text) & " | sz=" & ((size of e) as text) & linefeed
          end try
        end repeat
      on error errm
        set out to out & "  ERR: " & errm & linefeed
      end try
    end repeat
  end repeat
  return out
end tell
EOF
