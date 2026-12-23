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
    print('token=', TOKEN)

st, r = req('POST', '/register', {
    'instructions_patch_url': 'https://cn.version.battlenet.com.cn/patch',
    'instructions_product': 'Bna'})
print('REGISTER', st, json.dumps(r, ensure_ascii=False)[:200])

uri = r.get('response_uri') if isinstance(r, dict) else None
if uri:
    st, r = req('GET', uri)
    print('LOCATE', st, json.dumps(r, ensure_ascii=False)[:120])

st, r = req('POST', '/install', {
    'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'],
    'instructions_patch_url': 'https://cn.version.battlenet.com.cn/patch',
    'instructions_product': 'Bna',
    'uid': 'battle.net'})
print('INSTALL-BOOTSTRAP', st, json.dumps(r, ensure_ascii=False)[:200])

st, r = req('POST', '/install/battle.net', {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''})
print('INSTALL-FORM', st, json.dumps(r, ensure_ascii=False)[:200])

form = r.get('form') if isinstance(r, dict) else None
if form:
    form['finalized'] = True
    st, r2 = req('POST', '/install/battle.net', form)
    print('INSTALL-FINAL', st, json.dumps(r2, ensure_ascii=False)[:300])
else:
    print('NO_FORM')
