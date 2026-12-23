a2w7Jw==
a2w7Jw==
read -r P64
echo "B64LEN=${#P64}"
PW=$(printf %s "$P64" | base64 -d)
echo "PWLEN=${#PW}"
printf '%s\n' "$PW" | sudo -S -k -v 2>/dev/null && echo SUDO_OK || echo SUDO_FAIL
sudo chown -R zhaozicheng:admin /Users/Shared/Blizzard /Users/Shared/Battle.net && echo CHOWN_DONE
sudo chmod -R u+rwX /Users/Shared/Blizzard /Users/Shared/Battle.net && echo CHMOD_DONE
ls -ln /Users/Shared/Blizzard | head -4
