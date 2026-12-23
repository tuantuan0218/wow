echo "==VDISPLAY=="
pgrep -fl vdisplay || echo VDISPLAY_DEAD
echo "==APP=="
du -sk /Applications/Battle.net.app 2>/dev/null
ls -la /Applications/Battle.net.app/Contents/MacOS/ 2>/dev/null | head -6
echo "==AGENT=="
ps aux | grep -iE "Agent|Battle" | grep -v grep | head -8
echo "==DISK=="
df -h / | tail -1
echo "==NET=="
for p in $(pgrep -f "Battle.net-Setup"); do lsof -p $p -i 2>/dev/null | tail -3; done
echo "==LOGTAIL=="
L=/Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-20261223T002727.log
grep -vE "UpdateInstallStatus" "$L" | tail -8
tail -2 "$L"
