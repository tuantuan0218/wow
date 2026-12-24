echo "===== ??? CGEvent ? GUI ??????????: ? launchctl bootstrap ? unlock ???? GUI ???? ====="
cat > /tmp/rununlock.sh <<'SH'
#!/bin/zsh
/usr/bin/swift /Users/zhaozicheng/.bin/unlock2.swift
SH
chmod +x /tmp/rununlock.sh
sudo -n launchctl asuser $(id -u zhaozicheng) /tmp/rununlock.sh 2>&1
sleep 2
sudo -n log show --last 15s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "handleUnlockResult|No shield|UA locked" | tail -3
echo "===?????==="
sudo -n log show --last 30s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -cE "shieldWindowShowing:1"
