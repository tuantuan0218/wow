echo "===== ? 8 ?????? ====="
sleep 8
sudo -n log show --last 40s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "shieldWindowShowing|No shield|handleUnlockResult" | tail -4
