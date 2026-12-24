echo "=== pmset lock ????(????) ==="
sudo -n pmset -a lock 0 2>&1
echo "rc=$?"
sudo -n pmset -g | grep -iE "lock"
