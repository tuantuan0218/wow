#!/bin/bash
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
test_one "get-frontmost-WoW" 'tell application "System Events" to get frontmost of app process "World of Warcraft"'
test_one "activate-app" 'tell application "World of Warcraft" to activate'
test_one "keystroke-given" 'tell application "System Events" to keystroke "a" given {command down}'
test_one "keystroke-key" 'tell application "System Events" to keystroke key "a"'
