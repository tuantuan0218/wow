#!/bin/bash
L="/Applications/World of Warcraft/_forever_/Logs"
ls -lat "$L" | head -10
echo "--- CPU"
ps aux | grep "World of Warcraft.app" | grep -v grep | awk '{print $2, $3, $10}' | head -2
echo "--- Connection tail"
tail -c 500 "$L/Connection.log" 2>/dev/null
echo "--- General tail"
tail -c 500 "$L/General.log" 2>/dev/null
echo "--- WowConnection tail"
tail -c 500 "$L/WowConnection.log" 2>/dev/null
