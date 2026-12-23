echo "==SUDO_SYSADMINCTL=="
printf '%s\n' "kl;'" | sudo -S -k -v 2>/dev/null && echo SUDO_OK
sudo sysadminctl -screenLock off 2>&1 | head -3
echo "==DUMP_POLICY=="
sudo security authorizationdb read system.login.screensaver 2>/dev/null | grep -A2 "class\|mechanisms" | head -12
echo "==REBOOT=="
sudo reboot 2>&1 | head -2
echo reboot_cmd_sent
