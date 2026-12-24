echo "=== ??????: ??=??????? ==="
sudo -n log show --last 5m --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "shieldWindowShowing|No shield|inform UA" | tail -4
echo "=== ????????????? ==="
sudo -n log show --last 5m --style compact --predicate "process == \"loginwindow\" AND eventMessage CONTAINS \"Placeholder\"" 2>/dev/null | tail -2
