echo "=== pmset ????? lock ==="
man pmset 2>/dev/null | col -b | grep -iE -A1 "lock" | head -10
echo "=== iOS ??? macOS ???? ==="
sudo -n pmset -g sched 2>/dev/null | head -2
