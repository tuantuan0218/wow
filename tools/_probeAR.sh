echo "===== ????: ??->??,??????? ====="
sudo -n pmset displaysleepnow
sleep 3
caffeinate -u -t 2 2>/dev/null
sleep 3
sudo -n log show --last 20s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "Placeholder|inform UA locked|enqueueLockScreenRequest" | head -3
echo "===== (?=?) ====="
