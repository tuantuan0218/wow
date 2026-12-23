echo ===STATE===
cat /Users/Shared/Battle.net/Agent/Agent.dat; echo
pgrep -f 'Agent.9922/Agent.app' | tr '\n' ' '; echo
echo ===AUTH0_TEST===
/usr/bin/python3 - <<'PYEOF'
import hashlib, urllib.request, subprocess
AGENTBIN='/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'
AUTH0=hashlib.sha256(AGENTBIN.encode()).hexdigest()
PORT=open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
out=subprocess.run(['pgrep','-f','Agent.9922/Agent.app/Contents/MacOS/Agent'],capture_output=True,text=True).stdout.split()
PID=out[0] if out else ''
print('port=%s pid=%s auth0=%s' % (PORT, PID, AUTH0[:16]))
import urllib.request
r=urllib.request.Request('http://127.0.0.1:%s/agent'%PORT, headers={'Authorization':AUTH0,'pid':PID})
try:
    resp=urllib.request.urlopen(r,timeout=8)
    print('AUTH0 GET /agent ->', resp.status, resp.read().decode()[:200])
except Exception as e:
    code=getattr(e,'code',None)
    print('AUTH0 GET /agent ->', code, type(e).__name__)
    if code:
        try: print(e.read().decode()[:150])
        except Exception: pass
PYEOF
echo ===DONE===
