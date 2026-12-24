echo "===== ?????? autounlock ??? 3 ?????. ????? ====="
sleep 6
sudo -n log show --last 30s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "shieldWindowShowing|No shield|handleUnlockResult" | tail -3
echo "===== autounlock ??(??????) ====="
pgrep -f autounlock.sh | head -1
