echo "==WAKE_HIST=="
pmset -g log 2>/dev/null | grep -E "Wake from|DarkWake|Entering Sleep" | tail -8
echo "==CLAM=="
pmset -g log 2>/dev/null | grep -iE "clamshell|lid" | tail -5
echo "==DISPLAY_STATE=="
ioreg -l -w 0 2>/dev/null | grep -iE "\"AppleClamshellState\"|\"DisplaySleepEnabled\"" | head -4
echo "==SECURITYAGENT=="
ps aux | grep -E "SecurityAgent|loginwindow" | grep -v grep
echo "==LAST_LOGINSVC=="
log show --last 30m --predicate 'process == "loginwindow"' --style compact 2>/dev/null | grep -viE "SkyLight|deathwatch" | tail -12
