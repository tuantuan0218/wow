echo "==AUDIT_AUTH=="
log show --last 8m --predicate 'eventMessage CONTAINS[c] "unlock" OR eventMessage CONTAINS[c] "password" OR subsystem CONTAINS "screensharing" OR process == "screensharingd"' --style compact 2>/dev/null | tail -15
echo "==SHARE_ERR=="
log show --last 8m --predicate 'process == "screensharingd"' --style compact 2>/dev/null | grep -iE "error|fail|agent|input|event" | tail -10
echo "==HID-events=="
log show --last 4m --predicate 'subsystem == "com.apple.iohideventsystem"' --style compact 2>/dev/null | grep -iE "KeyboardEvent|HIDKeyboard|key" | tail -6
