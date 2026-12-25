#!/bin/bash
# scpt_bisect.sh — 分段测 System Events 术语
T=/tmp
echo 'tell application "System Events" to count processes' > $T/a.scpt
echo 'osascript a:' ; sudo launchctl asuser 501 osascript $T/a.scpt 2>&1
printf 'tell application "System Events" to set frontmost of app process "World of Warcraft" to true\n' > $T/b.scpt
echo 'osascript b:' ; sudo launchctl asuser 501 osascript $T/b.scpt 2>&1
printf 'tell application "System Events" to keystroke " "\n' > $T/c.scpt
echo 'osascript c:' ; sudo launchctl asuser 501 osascript $T/c.scpt 2>&1
printf 'deley 1\n' > $T/d.scpt
echo 'osascript d:' ; sudo launchctl asuser 501 osascript $T/d.scpt 2>&1
