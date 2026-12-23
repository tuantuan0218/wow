echo ===STEP1_CLEAR===
sudo -n pkill -f 'Battle.net-Setup' 2>/dev/null; echo "setup rc=$?"
sudo -n pkill -f 'Agent.9922/Agent.app' 2>/dev/null; echo "agent rc=$?"
sleep 1
echo ===STEP2_WRITE_GO===
cat > /tmp/bnet_go.py <<'PYEOF'
import json, urllib.request, hashlib, os, sys, ctypes
PORT = int(sys.argv[1])
lib = ctypes.CDLL('/usr/lib/libproc.dylib')
buf = ctypes.create_string_buffer(4096)
lib.proc_pidpath(os.getpid(), buf, 4096)
mypath = buf.value.decode()
auth = hashlib.sha256(mypath.encode()).hexdigest()
print('mypath=', mypath)
body = json.dumps({
    'language': ['zhCN'],
    'shortcut': 'all',
    'tome_torrent': '',
    'finalized': True,
}).encode()
req = urllib.request.Request(
    'http://127.0.0.1:%d/install/battle.net' % PORT,
    data=body, method='POST',
    headers={'Authorization': auth, 'pid': str(os.getpid()),
             'Content-Type': 'text/plain'})
try:
    r = urllib.request.urlopen(req, timeout=20)
    print('STATUS', r.status)
    print(r.read().decode())
except Exception as e:
    print('ERR', type(e).__name__, e)
    try:
        print(e.read().decode())
    except Exception:
        pass
PYEOF
echo ===STEP3_LAUNCH_AGENT===
sudo -n nohup /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent --locale=zhCN --session=998877661100 >/tmp/agent_out.log 2>&1 &
echo "agent launched pid=$!"
PORT=53909
echo ===STEP4_WAIT_PORT===
for i in $(seq 1 30); do
  P2=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
  [ -n "$P2" ] && PORT=$P2
  R=$(curl -s -m 2 "http://127.0.0.1:$PORT/" 2>/dev/null)
  if [ -n "$R" ]; then echo "ALIVE port=$PORT after ${i} tries"; echo "$R" | head -c 600; echo; break; fi
  sleep 1
done
echo ===STEP5_TRIGGER===
python3 /tmp/bnet_go.py "$PORT" 2>&1
echo ===STEP6_KEEPALIVE===
sudo -n nohup bash -c "while true; do curl -s -m 2 http://127.0.0.1:$PORT/ >/dev/null 2>&1; sleep 3; done" >/dev/null 2>&1 &
echo "keepalive on $PORT pid=$!"
echo ===STEP7_VERIFY===
sleep 10
ps aux | grep 'Agent.9922' | grep -v grep | head -3
echo ---OPS---
tail -12 $(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-*.log | head -1) 2>/dev/null | cut -c1-200
echo ===DONE===
