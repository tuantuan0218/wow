echo ===START_CAP===
sudo -n tcpdump -i lo0 -A -s 0 port 49408 >/tmp/cap.txt 2>&1 &
sleep 2
echo ===LAUNCH_SETUP===
nohup /Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup --installpath="/Applications/Battle.net.app" >/tmp/setup_out.log 2>&1 &
echo "setup pid=$!"
sleep 25
sudo -n pkill tcpdump 2>/dev/null
sleep 1
echo ===CAP_SIZE===
wc -c /tmp/cap.txt
echo ===AUTH===
grep -a 'Authorization' /tmp/cap.txt | sort -u | head -5
echo ===REQ_LINES===
grep -aE '^(GET|POST) /' /tmp/cap.txt | sort -u | head -8
grep -a '^pid:' /tmp/cap.txt | sort -u | head -3
echo ===POST_BODY===
grep -a -A6 'POST /install' /tmp/cap.txt | head -30
echo ===AGENT_ALIVE===
curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://127.0.0.1:49408/
ps aux | grep 'Agent.9922' | grep -v grep | grep -v 'nohup' | head -3
echo ===DONE===
