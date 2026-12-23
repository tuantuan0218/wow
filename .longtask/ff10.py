import json, urllib.request, urllib.error, os, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 53934
BASE = 'http://127.0.0.1:%d' % PORT
TOKEN = ['']

def req(method, path, body=None):
    h = {'Content-Type': 'application/json'}
    if TOKEN[0]:
        h['Authorization'] = TOKEN[0]
        h['pid'] = str(os.getpid())
    r = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None, headers=h)
    try:
        resp = urllib.request.urlopen(r, timeout=25)
        raw = resp.read().decode()
        return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {'raw': raw[:300]}

st, agent = req('GET', '/agent')
TOKEN[0] = agent.get('authorization', '')
print('GET /agent', st, 'token=', TOKEN[0], 'state=', agent.get('state'))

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
print('POST /install/battle.net status=', st)
print(json.dumps(resp, ensure_ascii=False)[:600])

st, game = req('GET', '/game/battle.net')
print('GET /game/battle.net status=', st)
print(json.dumps(game, ensure_ascii=False)[:600])
