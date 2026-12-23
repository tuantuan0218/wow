pkill -f 'ff26_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff27_win.py <<'PYEOF'
import json, urllib.request, urllib.error, hashlib, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
TOK = ['13518215944678752145']
PIDH = ['5429']
PATCH_URL = 'https://us.version.battle.net/patch'

def agent_pid():
    try:
        out = subprocess.run(['pgrep', '-x', 'Agent'], capture_output=True, text=True, timeout=5).stdout.split()
        return out[0] if out else ''
    except Exception:
        return ''

def call(token, pid, method='GET', path='/agent', body=None):
    H = {'Authorization': str(token), 'pid': str(pid), 'Content-Type': 'application/json'}
    r = urllib.request.Request('http://127.0.0.1:%s%s' % (PORT, path), method=method,
        data=json.dumps(body).encode() if body is not None else None, headers=H)
    try:
        resp = urllib.request.urlopen(r, timeout=20)
        raw = resp.read().decode()
        return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {'raw': raw[:200]}
    except Exception as ex:
        return -1, {'err': str(ex)[:80]}

def req(method='GET', path='/agent', body=None):
    st, r = call(TOK[0], PIDH[0], method, path, body)
    if st == 401:
        st2, r2 = call(TOK[0], PIDH[0], 'GET', '/agent')
        if st2 == 200 and isinstance(r2, dict) and r2.get('authorization'):
            TOK[0] = str(r2['authorization'])
            st, r = call(TOK[0], PIDH[0], method, path, body)
    return st, r

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def main():
    st, agent = req()
    log(f'GET /agent {st}')
    if st == 200:
        log('agent=' + json.dumps(agent, ensure_ascii=False)[:260])
        if isinstance(agent, dict) and agent.get('authorization'):
            TOK[0] = str(agent['authorization'])
    st, r = req('POST', '/register', {'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:220]}')
    uri = r.get('response_uri', '') if isinstance(r, dict) else ''
    if 'locate' in uri:
        st, r2 = req('GET', uri)
        log(f'LOCATE-GET {st} {json.dumps(r2, ensure_ascii=False)[:700]}')
        if st == 200 and isinstance(r2, dict):
            form = r2.get('form')
            if form:
                form['finalized'] = True
                if 'install_path' not in form:
                    form['install_path'] = '/Applications'
                if 'game_dir' not in form and 'game_dir' in str(r2):
                    pass
                st, r3 = req('POST', uri, form)
                log(f'LOCATE-FINAL {st} {json.dumps(r3, ensure_ascii=False)[:250]}')
                st, r = req('POST', '/register', {'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna'})
                log(f'REGISTER2 {st} {json.dumps(r, ensure_ascii=False)[:220]}')
                uri = r.get('response_uri', '') if isinstance(r, dict) else ''
    if 'locate' in uri:
        log('STILL_LOCATE: need product.db patch, aborting chain')
        return
    st, r = req('POST', '/install', {'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'], 'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna', 'uid': 'battle.net'})
    log(f'BOOTSTRAP {st}')
    st, r = req('POST', '/install/battle.net', {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': '', 'install_path': '/Applications', 'game_dir': '/Applications/Battle.net.app'})
    log(f'FORM {st}')
    form = r.get('form') if isinstance(r, dict) else None
    if not form:
        log('NO_FORM ' + json.dumps(r, ensure_ascii=False)[:200])
        return
    form['finalized'] = True
    st, r = req('POST', '/install/battle.net', form)
    log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:250]}')
    deadline = time.time() + 300
    started = False
    while time.time() < deadline:
        time.sleep(5)
        st, game = req('GET', '/game/battle.net')
        if st == 200:
            prog = game.get('background_download_progress', 0)
            cur = game.get('update_bytes_current', [0, 0, 0])
            tot = game.get('update_bytes_total', [0, 0, 0])
            done = game.get('background_download_complete', False)
            log(f'prog={prog} cur={cur} tot={tot} done={done}')
            if any(x > 0 for x in tot):
                started = True
                log('*** DOWNLOAD STARTED ***')
            if done and started:
                log('DOWNLOAD COMPLETE')
                return
        else:
            log(f'game poll {st}')

main()
PYEOF
nohup /usr/bin/python3 /tmp/ff27_win.py >/tmp/ff27_out.log 2>&1 &
echo "ff27 pid=$!"
sleep 30
echo ===FF27_HEAD===
head -18 /tmp/ff27_out.log
echo ===DONE===
