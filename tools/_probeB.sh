echo "===== 1. ???????????? ====="
sudo -n log show --last 4m --style compact --predicate "process == \"loginwindow\" OR process == \"SecurityAgent\" OR process == \"ScreenSaverEngine\"" 2>/dev/null | grep -iE "shield|lock|auth|credential|agent" | tail -15
echo "===== 2. ??????(????allow) ====="
sudo -n security authorizationdb read system.login.screensaver 2>/dev/null | grep -A2 "key>rule"
echo "===== 3. ????????? ====="
sudo -n log show --last 4m --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "shieldWindowShowing" | tail -3
