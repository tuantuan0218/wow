#!/bin/bash
set -x
osascript -e 'tell application "System Events" to get name of first process whose frontmost is true' 2>&1
echo '--- UU/GV host on mac'
ls /Applications/ 2>/dev/null | grep -iE 'uu|网易|gameviewer|remote'
ls ~/Applications/ 2>/dev/null | grep -iE 'uu|网易|gameviewer'
pgrep -fl -iE 'uu|gameviewer' | head -5
echo '--- battle procs'
pgrep -fl -i battle | head -5
