#!/bin/bash
# scpt_bisect2.sh — 术语变体试探
T=/tmp
tryot() { echo "--- $1"; sudo launchctl asuser 501 osascript $2 2>&1; echo "rc=$?"; }
echo 'tell application "System Events" to set frontmost of application "World of Warcraft" to true' > $T/a.scpt
tryot "frontmost(application)" $T/a.scpt
echo 'tell application "System Events" to get name of every app process whose visible is true' > $T/b.scpt
tryot "visible apps" $T/b.scpt
echo 'tell application "System Events" to keystroke "a"' > $T/c.scpt
tryot "keystroke a" $T/c.scpt
echo 'tell application "System Events" to delay 1' > $T/d.scpt
tryot "delay 1" $T/d.scpt
