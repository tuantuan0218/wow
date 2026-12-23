pkill -f 'ff30_win.py' 2>/dev/null
sleep 1
echo ===BACKUP_SHELL===
sudo -n mkdir -p /tmp/bna_shell_bak
sudo -n cp -a /Applications/Battle.net.app /tmp/bna_shell_bak/ 2>/dev/null; echo "backup rc=$?"
sudo -n du -sh /tmp/bna_shell_bak 2>/dev/null
echo ===CAP_BEFORE===
NEWPORT=$(cat /Users/Shared/Battle.net/Agent/Agent.dat)
sudo -n tcpdump -i lo0 -A -s 0 port "$NEWPORT" >/tmp/cap9.txt 2>&1 &
sleep 3
echo ===KILL_SHELL_CLIENTS===
kill 5429 2>/dev/null; echo "kill5429 rc=$?"
sleep 1
echo ===REMOVE_SHELL===
sudo -n rm -rf /Applications/Battle.net.app
echo "removed, exists=$(ls -d /Applications/Battle.net.app 2>/dev/null | wc -l)"
echo ===WAIT_SETUP_REACT===
sleep 25
sudo -n pkill tcpdump 2>/dev/null
sleep 1
echo ===CAP9_TOKENS===
grep -aoE 'Authorization: [0-9]+' /tmp/cap9.txt | sort -u | head -3
grep -aoE 'pid: [0-9]+' /tmp/cap9.txt | sort -u | head -3
echo ===CAP9_REQS===
grep -aoE '(GET|POST) /[a-z_./-]+ HTTP' /tmp/cap9.txt | sort | uniq -c | sort -rn | head -12
echo ===CAP9_BODY===
grep -a -A6 'POST /update' /tmp/cap9.txt | head -25
grep -a -A10 'POST /install' /tmp/cap9.txt | head -30
echo ===VERSION_STATE===
ps aux | grep -c 'Battle.net-Setup' 
echo ===DONE===
