PORT=$(tr -dc '0-9' < /Users/Shared/Battle.net/Agent/Agent.dat 2>/dev/null)
echo "PORT=$PORT"
echo ===LISTEN===
lsof -nP -iTCP -sTCP:LISTEN 2>/dev/null | grep -E "Agent|$PORT" | head -5
echo ===GET_ROOT===
curl -s -m 5 "http://127.0.0.1:$PORT/" | head -c 1200; echo
echo ===WRITE_GO===
cat > /tmp/bnet_go.py <<'PYEOF'
import json, urllib.request, hashlib, os, sys
PORT = int(sys.argv[1])
buf_size = 4096
import ctypes
lib = ctypes.CDLL('/usr/lib/libproc.dylib')
buf = ctypes.create_string_buffer(buf_size)
lib.proc_pidpath(os.getpid(), buf, buf_size)
mypath = buf.value.decode()
auth = hashlib.sha256(mypath.encode()).hexdigest()
print('mypath=', mypath)
print('auth =', auth[:16], '...')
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
echo ===TRIGGER===
python3 /tmp/bnet_go.py "$PORT" 2>&1
echo ===VERIFY===
sleep 6
ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/ 2>/dev/null | head -4
AL=$(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/*.log 2>/dev/null | head -1)
echo "AGENTLOG: $AL"
tail -6 "$AL" 2>/dev/null | cut -c1-200
echo ===DONE===
