echo "==EVENT_WINDOW_WIDE=="
log show --start "2026-12-23 15:45:15" --end "2026-12-23 15:45:22" --predicate 'process == "WindowServer"' --style compact 2>/dev/null | grep -iE "HID|key|pointer|event" | head -20
echo "==IOHID_EVENT=="
log show --start "2026-12-23 15:45:15" --end "2026-12-23 15:45:22" 2>/dev/null | grep -iE "IOHIDSystem|postKeyboard|HIDEvent" | head -10
