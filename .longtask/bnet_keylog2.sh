log show --last 2m --predicate 'process == "loginwindow"' --style compact 2>/dev/null | grep -viE "SkyLight|deathwatch|pasteboard" | tail -14
echo "==SS_INPUT=="
log show --last 2m --predicate 'process == "screensharingd"' --style compact 2>/dev/null | grep -viE "keyboard input source|agent port" | tail -10
