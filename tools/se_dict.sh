#!/bin/bash
SE="/System/Library/CoreServices/System Events.app/Contents/MacOS/System Events"
echo "--- binary strings keystroke/click/activate ---"
strings "$SE" 2>/dev/null | grep -iE "keystroke|clickat|click at|actevate|activate|press" | sort -u | head -20
echo "--- dictionary files ---"
sudo find "/System/Library/CoreServices/System Events.app" -imaxdepth 4 -name "*.sdef" -o -name "*.scpt" -o -name "*.md" 2>/dev/null | head -10
