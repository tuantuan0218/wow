echo "=== ????: result: 5 ??????. ? handleUnlockResult ? result ?? ==="
echo "=== ???: ?????????. LAContext authenticate ? 01:24/01:26/01:28 ???. ??? ==="
echo "=== ? system.login.screensaver ????? loginwindow ?(???? system.login.keychain) ==="
for r in system.login.screensaver system.login.keychain system.auth_screensaver system.authentication.guest; do
  echo "-- $r"
  sudo -n security authorizationdb read "$r" 2>/dev/null | grep -E "rule|class" -A1 | head -4
done
