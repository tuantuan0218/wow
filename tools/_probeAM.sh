echo "=== sudo launchctl asuser 501 ?? ==="
sudo -n launchctl asuser 501 swift /tmp/unlock2.swift 2>&1 | head -2
sleep 2
echo "=== ???? ==="
sudo -n log show --last 20s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "handleUnlockResult|No shield|UA locked|Placeholder" | tail -4
