echo "=== macOS 26 ? pmset lock ???man ? ==="
man pmset 2>/dev/null | grep -E "^\s+lock" | head -3
echo "=== ? batt/ac ?? ==="
sudo -n pmset -b lock 0 2>&1; echo "b rc=$?"
sudo -n pmset -c lock 0 2>&1; echo "c rc=$?"
sudo -n pmset -g | grep -iE "lock" 
