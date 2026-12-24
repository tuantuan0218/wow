echo "=== ? readUseDefaultScreenLockUI ?? ==="
strings /System/Library/CoreServices/loginwindow.app/Contents/MacOS/loginwindow 2>/dev/null | grep -iE "UseDefaultScreenLock|DefaultScreenLockUI|ScreenLockUI|RequirePassword|lockOnDisplay" | head -10
echo "=== ??: ???????(deny?) ==="
strings /System/Library/CoreServices/loginwindow.app/Contents/MacOS/loginwindow 2>/dev/null | grep -iE "^Disable|Disable[A-Z]" | sort -u | head -15
