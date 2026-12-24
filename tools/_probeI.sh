echo "=== ??: ????????(???->????????) ==="
sudo -n pmset displaysleepnow
sleep 3
sudo -n pmset -a displaysleep 10 2>/dev/null
echo "=== ?? 5 ????+??????? ==="
sudo -n log show --last 30s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "enqueueLockScreenRequest|setPasswordFieldPlaceholder|shieldWindowRaised" | head -4
