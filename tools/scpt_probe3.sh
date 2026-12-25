#!/bin/bash
# scpt_probe3.sh — 找可用写类术语（每个后台跑8s防挂）
T=/tmp
test_one() {
  name="$1"; scpt="$2"
  printf '%s\n' "$scpt" > $T/t.scpt
  rm -f $T/o.out 2>/dev/null
  (sudo launchctl asuser 501 osascript $T/t.scpt > $T/o.out 2>&1 &)
  sleep 6
  echo "=== $name" 
  head -c 300 $T/o.out 2>/dev/null; echo ""
}
test_one "actevate-app" 'tell application "World of Warcraft" to actevate'
test_one "click-500-500" 'tell application "System Events" to click at {500, 500}'
test_one "keystroke-a" 'tell application "System Events" to keystroke "a"'
test_one "frontmost-app" 'tell application "System Events" to set frontmost of app "World of Warcraft" to true'
