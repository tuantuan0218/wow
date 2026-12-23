echo "==FULL_LOG_WINDOW=="
# 点击 15:46:29 前后 30 秒 loginwindow 全量
log show --start "2026-12-23 15:46:20" --end "2026-12-23 15:46:50" --predicate 'process == "loginwindow"' --style compact 2>/dev/null | grep -viE "SkyLight|deathwatch|pasteboard|XPCError" | head -25
echo "==POINTER_LOG=="
log show --start "2026-12-23 15:46:20" --end "2026-12-23 15:46:50" 2>/dev/null | grep -iE "pointer|mouse|cursor move|CGEvent" | head -8
