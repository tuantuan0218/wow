import json, urllib.request, urllib.error, hashlib, sys

PORT = sys.argv[1]
PPATH = sys.argv[2]
PID = sys.argv[3]
auth = hashlib.sha256(PPATH.encode()).hexdigest()
print('identity path =', PPATH)
print('auth =', auth, 'pid =', PID)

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
h = {'Authorization': auth, 'pid': PID, 'Content-Type': 'application/json'}
r = urllib.request.Request('http://127.0.0.1:%s/install/battle.net' % PORT,
    data=json.dumps(form).encode(), method='POST', headers=h)
try:
    resp = urllib.request.urlopen(r, timeout=25)
    print('STATUS', resp.status)
    print(resp.read().decode()[:500])
except urllib.error.HTTPError as e:
    print('HTTP', e.code, e.read().decode()[:300])
except Exception as e:
    print('ERR', type(e).__name__, e)
