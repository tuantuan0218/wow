echo "==KERNEL_HID=="
log show --last 10m --predicate 'subsystem == "com.apple.iohideventsystem"' --style compact 2>/dev/null | tail -6
echo "==LOGINWIN_KEY=="
log show --last 10m --predicate 'process == "loginwindow" AND (eventMessage CONTAINS[c] "key" OR eventMessage CONTAINS[c] "field" OR eventMessage CONTAINS[c] "auth")' --style compact 2>/dev/null | grep -v SkyLight | tail -8
echo "==REMOTE_INPUT=="
log show --last 10m --predicate 'process CONTAINS "screensharing" OR eventMessage CONTAINS[c] "postEvent" OR eventMessage CONTAINS[c] "inject"' --style compact 2>/dev/null | grep -iE "event|input|hid" | tail -8
echo "==TCC_SCREEN=="
sudo -n log show --last 5m 2>/dev/null | grep -iE "tcc|kTCCService" | tail -4 || echo need-sudo
