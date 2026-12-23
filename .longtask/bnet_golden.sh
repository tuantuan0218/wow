#!/bin/bash
# 黄金窗点亮: displaysleepnow + caffeinate -u 唤醒显示, 90s 内有效
PW="kl;'"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || exit 9
sudo pmset displaysleepnow 2>/dev/null
sleep 3
sudo caffeinate -u -t 120 >/dev/null 2>&1 &
sleep 5
echo WAKE_ASSERTED
sudo pmset -g assertions 2>/dev/null | grep -iE 'PreventUserIdleDisplay|UserIsActive' | head -4
echo ===DONE===
