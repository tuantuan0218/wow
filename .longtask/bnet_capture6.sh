pkill -f 'ff23_win.py' 2>/dev/null
sleep 1
echo ===PS_DETAIL===
ps -p 7742 -o pid,user,lstart,command 2>/dev/null | cut -c1-160
ps -p 7744 -o pid,user,lstart,command 2>/dev/null | cut -c1-160
echo ===AGENT_DIRS===
ls -la /Users/Shared/Battle.net/Agent/ | grep -iE 'agent' | head -8
echo ===CAPTURE_SETUP===
sudo -n tcpdump -i lo0 -A -s 0 port 51109 >/tmp/cap6.txt 2>&1 &
sleep 2
nohup /Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup --installpath="/Applications/Battle.net.app" >/tmp/setup_out6.log 2>&1 &
echo "setup pid=$!"
sleep 22
sudo -n pkill tcpdump 2>/dev/null
sleep 1
echo ===CAP6_AUTH===
grep -a 'Authorization' /tmp/cap6.txt | sort -u | head -4
echo ===CAP6_REQ===
grep -aE '^(GET|POST) /' /tmp/cap6.txt | sort -u | head -10
echo ===CAP6_PIDHDR===
grep -a '^pid:' /tmp/cap6.txt | sort -u | head -3
echo ===CAP6_POSTBODY===
grep -a -A8 'POST /install/battle.net' /tmp/cap6.txt | head -40
echo ===CAP6_SIZE===
wc -c /tmp/cap6.txt
echo ===DONE===
