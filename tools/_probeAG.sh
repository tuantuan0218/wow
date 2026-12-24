echo "=== ????! ???????? ==="
sleep 2
sudo -n log show --last 30s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "handleUnlockResult|No shield|unlock|Unlock" | tail -4
