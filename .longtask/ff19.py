import json, urllib.request, urllib.error, hashlib, subprocess

port = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
pid = subprocess.run(['pgrep', '-f', 'Agent.9922/Agent.app/Contents/MacOS/Agent'],
                     capture_output=True, text=True).stdout.split()[0]
H = {'Authorization': hashlib.sha256(
    b'/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent').hexdigest(),
    'pid': pid}
r = urllib.request.Request('http://127.0.0.1:%s/agent' % port, headers=H)
d0 = json.loads(urllib.request.urlopen(r, timeout=10).read().decode())
tok = d0.get('authorization', '')
if tok:
    H['Authorization'] = str(tok)
r = urllib.request.Request('http://127.0.0.1:%s/game/battle.net' % port, headers=H)
d = json.loads(urllib.request.urlopen(r, timeout=10).read().decode())
for k in sorted(d.keys()):
    v = d[k]
    if isinstance(v, (dict, list)) and len(str(v)) > 90:
        v = str(v)[:90]
    print(k, '=', v)
