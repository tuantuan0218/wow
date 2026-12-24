echo "=== osascript ???????(auth_value=2=allow)! ???????????? ==="
osascript -e "tell application \"System Events\" to keystroke \"kl;\"" -e "delay 0.3" -e "tell application \"System Events\" to key code 36" 2>&1
echo "rc=$?"
sleep 1
echo "=== ????? ==="
sudo -n log show --last 20s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "inform UA locked|No shield on user active|shieldWindow" | tail -3
