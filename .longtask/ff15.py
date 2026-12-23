import json, urllib.request, urllib.error, hashlib, sys, time

PORT = sys.argv[1]
PID = sys.argv[2] if len(sys.argv) > 2 else ''
BASE = 'http://127.0.0.1:%s' % PORT
INNER = '/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup'
AUTH = hashlib.sha256(INNER.encode()).hexdigest()
H = {'Authorization': AUTH, 'pid': PID, 'Content-Type': 'application/json'}

def req(method, path, body=None):
    r = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None, headers=H)
    for _ in range(6):
        try:
            resp = urllib.request.urlopen(r, timeout=30)
            raw = resp.read().decode()
            return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {'raw': raw[:200]}
        except Exception:
            time.sleep(2)
    return -1, {}

st, agent = req('GET', '/agent')
print('GET /agent', st, 'state=', agent.get('state'))
TOKEN = agent.get('authorization', '')
if TOKEN:
    H['Authorization'] = str(TOKEN)

# step1: 初始 POST 拿 form
st, r1 = req('POST', '/install/battle.net', {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''})
print('STEP1', st)
print(json.dumps(r1, ensure_ascii=False)[:300])

form = r1.get('form') if isinstance(r1, dict) else None
if form is None:
    print('NO_FORM')
    sys.exit(0)
form['finalized'] = True

# step2: 回传完整 form + finalized:true
st, r2 = req('POST', '/install/battle.net', form)
print('STEP2', st)
print(json.dumps(r2, ensure_ascii=False)[:400])
