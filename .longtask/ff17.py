import json, urllib.request, urllib.error, hashlib, sys, time

PORT = sys.argv[1]
PID = sys.argv[2] if len(sys.argv) > 2 else ''
BASE = 'http://127.0.0.1:%s' % PORT
INNER = '/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup'
H = {'Authorization': hashlib.sha256(INNER.encode()).hexdigest(), 'pid': PID,
     'Content-Type': 'application/json'}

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
tok = agent.get('authorization', '')
if tok:
    H['Authorization'] = str(tok)
st, game = req('GET', '/game/battle.net')
if st != 200:
    print('GAME', st, json.dumps(game)[:200])
    sys.exit(0)
keys = ['state', 'install_path', 'install_dir', 'progress', 'download_progress',
        'background_download_progress', 'background_download_complete',
        'update_bytes_current', 'update_bytes_total', 'write_rate', 'status']
out = {k: game.get(k) for k in keys if k in game}
print('GAME keys:', json.dumps(out, ensure_ascii=False))
for k in ('install_path', 'install_dir'):
    if k in game:
        print(k, '=', game[k])
