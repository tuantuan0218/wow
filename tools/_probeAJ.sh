echo "=== 5??? loginwindow ??????(??????) ==="
sudo -n log show --last 5m --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | tail -6
