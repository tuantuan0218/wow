cat > /tmp/bnet_go14.py <<'PYEOF'
import json, urllib.request, urllib.error, hashlib, sys, time

PORT = sys.argv[1] if len(sys.argv) > 1 else '53934'
PID = sys.argv[2] if len(sys.argv) > 2 else ''
BASE = 'http://127.0.0.1:%s' % PORT
INNER = '/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup'
AUTH = hashlib.sha256(INNER.encode()).hexdigest()
H = {'Authorization': AUTH, 'pid': PID, 'Content-Type': 'application/json'}

def req(method, path, body=None):
    r = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None, headers=H)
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

st, agent = (None, {})
for _ in range(8):
    st, agent = req('GET', '/agent')
    if st == 200:
        break
    time.sleep(2)
print('GET /agent', st, 'state=', agent.get('state'), 'auth=', str(agent.get('authorization'))[:20])
TOKEN = agent.get('authorization', '')
if TOKEN:
    H['Authorization'] = str(TOKEN)
    print('using token for POST:', TOKEN)

form = {
    'authentication': {'error': 0},
    'eula': {'error': 0, 'eula': True},
    'finalized': True,
    'game_dir': {
        'default': '/Applications/',
        'dirname': 'Battle.net.app',
        'error': 0,
        'game_dir': '/Applications/Battle.net.app',
        'required_space': 300000000,
        'required_space_info': {'size': 300000000, 'state': 1009},
        'warning': 806
    },
    'language': {
        'error': 0,
        'language': ['zhCN'],
        'selected_asset_locale': 'zhCN',
        'selected_locale': 'zhCN',
        'speech_language': ['zhCN'],
        'text_language': ['zhCN']
    },
    'shortcut': 'all',
    'tome_path': {'error': 0}
}
st, resp = req('POST', '/install/battle.net', form)
print('POST /install/battle.net', st)
print(json.dumps(resp, ensure_ascii=False)[:400])

st, game = req('GET', '/game/battle.net')
print('GET /game/battle.net', st)
print(json.dumps(game, ensure_ascii=False)[:400])
PYEOF
echo ===RUN===
python3 /tmp/bnet_go14.py 49408 2>&1
echo ===DONE===
