#!/bin/bash
pkill -f osascript 2>/dev/null
echo "model: $(sysctl -n hw.model)"
echo "mem:   $(sysctl -n hw.memsize)"
echo "console: $(stat -f %Su /dev/console)"
echo "--- battle procs"
pgrep -fl -i battle | head -5
echo "--- UU/GV host"
ls /Applications/ 2>/dev/null | grep -iE 'uu|网易|gameviewer|remote' || echo none
