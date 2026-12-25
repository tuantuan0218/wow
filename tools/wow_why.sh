#!/bin/bash
echo "=== procs"
ps aux | grep -iE "world of warcraft|blizzard" | grep -v grep | cut -c1-130 | head -5
echo "=== Errors newest"
ls -lat "/Applications/World of Warcraft/_forever_/Errors" 2>/dev/null | head -5
F=$(ls -t "/Applications/World of Warcraft/_forever_/Errors" 2>/dev/null | head -1)
echo "newest=$F"
head -c 400 "/Applications/World of Warcraft/_forever_/Errors/$F" 2>/dev/null
echo ""
echo "=== Logs newest"
ls -lat "/Applications/World of Warcraft/_forever_/Logs" 2>/dev/null | head -5
