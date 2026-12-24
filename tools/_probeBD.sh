echo "===== ????,autounlock ??? ====="
pgrep -f autounlock.sh | tr "\n" " "; echo ""
echo "===== ??????????(??? No? ?) ====="
ioreg -r -k AppleClamshellState | grep -oE "= (Yes|No)$" | head -1
echo "===== ????? unlock ====="
/usr/bin/swift /Users/zhaozicheng/.bin/unlock2.swift 2>&1
sleep 3
sudo -n log show --last 20s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "handleUnlockResult|No shield|unlock failed" | tail -3
