a2w7Jw==
read -r P64
PW=$(printf %s "$P64" | base64 -d)
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || { echo SUDO_FAIL; exit 9; }
sudo chown -R zhaozicheng:admin /Users/Shared/Blizzard /Users/Shared/Battle.net && echo CHOWN_DONE
sudo chmod -R u+rwX /Users/Shared/Blizzard /Users/Shared/Battle.net && echo CHMOD_DONE
ls -ln /Users/Shared/Blizzard | head -4
echo "==FRESH_OPEN=="
open -a /Users/zhaozicheng/Downloads/bns/Battle.net-Setup.app
sleep 8
pgrep -fl "Battle.net-Setup" || echo NOT_RUNNING
echo "==WINLIST=="
python3 /tmp/winlist.py 2>&1 | grep -iE "battle" || echo NO_WINDOW
echo "==LOG=="
L=$(ls -t /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-*.log | head -1); echo "LOG=$L"; tail -12 "$L"
