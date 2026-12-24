echo "=== ??UI?????/??. ???????: 01:28???? ==="
sudo -n log show --last 1m --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "LWDisplayWillSleep|enqueueLockScreen|LWDefaultScreenLockUI|CGSSessionSetScreenLockWindow" | head -8
echo "=== ??????: ??UI? ScreenLockUI.appex / uiagent ??,???? ==="
ps aux | grep -iE "[s]creenlock|[S]ecurityAgent" | awk "{print \$11}" | head -4
echo "=== ????: ??????? enqueue,?? password ???? CWDefaultScreenLockUI ??,? unlock ? LAContext. ? LAContext ?? = Touch ID ??. ? LA ??? ==="
defaults read com.apple.LocalAuthentication 2>/dev/null | head -10
sudo -n defaults read /Library/Preferences/com.apple.LocalAuthentication 2>/dev/null | head -10
