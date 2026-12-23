echo "==MY_KEY_WINDOW=="
log show --start "2026-12-23 15:45:15" --end "2026-12-23 15:45:25" 2>/dev/null | grep -iE "keyDown|KeyboardEvent|HIDKeyboard|IOHIDFamily|key event" | head -10
echo "==SCREENSHARE_EVENTS=="
log show --start "2026-12-23 15:45:15" --end "2026-12-23 15:45:25" --predicate 'process == "screensharingd"' --style compact 2>/dev/null | head -25
