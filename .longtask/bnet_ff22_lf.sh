pkill -f 'ff21_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff22_win.py <<'PYEOF'
import json, urllib.request, urllib.error, hashlib, sys, time, subprocess

AGENTBIN = '/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'
AUTH0 = hashlib.sha256(AGENTBIN.encode()).hexdigest()
TOKEN = [AUTH0]
PATCH_URL = 'https://us.version.battle.net/patch'

def agent_pid():
    try:
        out = subprocess.run(['pgrep', '-f', 'Agent.9922/Agent.app/Contents/MacOS/Agent'],
                             capture_output=True, text=True, timeout=5).stdout.split()
        return out[0] if out else ''
    except Exception:
        return ''

def get_port():
    try:
        return open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
    except Exception:
        return ''

def raw_req(method, path, body):
    port = get_port()
    pid = agent_pid()
    if not port or not pid:
        return -1, {'err': 'no port/pid'}
    H = {'Authorization': TOKEN[0], 'pid': pid, 'Content-Type': 'application/json'}
    r = urllib.request.Request('http://127.0.0.1:%s%s' % (port, path), method=method,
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
            return e.code, {'raw': raw[:400]}
    except Exception as ex:
        return -1, {'err': str(ex)[:100]}

def refresh_token():
    TOKEN[0] = AUTH0
    st, agent = raw_req('GET', '/agent', None)
    if st == 200:
        tok = agent.get('authorization', '')
        if tok:
            TOKEN[0] = str(tok)
    return st, agent

def req(method, path, body=None):
    st, r = raw_req(method, path, body)
    if st == 401:
        refresh_token()
        st, r = raw_req(method, path, body)
    return st, r

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def install_chain():
    for _ in range(10):
        st, agent = refresh_token()
        if st == 200:
            break
        time.sleep(2)
    log(f'GET /agent {st} body={json.dumps(agent, ensure_ascii=False)[:260]}')
    st, r = req('POST', '/register', {
        'instructions_patch_url': PATCH_URL,
        'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:180]}')
    resp_uri = r.get('response_uri', '') if isinstance(r, dict) else ''
    if 'locate' in resp_uri:
        st, form = req('GET', resp_uri)
        log(f'LOCATE-GET {st} {json.dumps(form, ensure_ascii=False)[:600]}')
        if st == 200 and isinstance(form, dict) and 'form' in form:
            f = form['form']
            f['finalized'] = True
            if 'install_path' not in f:
                f['install_path'] = '/Applications'
            st, r2 = req('POST', resp_uri, f)
            log(f'LOCATE-POST {st} {json.dumps(r2, ensure_ascii=False)[:250]}')
            st, r = req('POST', '/register', {
                'instructions_patch_url': PATCH_URL,
                'instructions_product': 'Bna'})
            log(f'REGISTER2 {st} {json.dumps(r, ensure_ascii=False)[:180]}')
            resp_uri = r.get('response_uri', '') if isinstance(r, dict) else ''
    st, r = req('POST', '/install', {
        'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'],
        'instructions_patch_url': PATCH_URL,
        'instructions_product': 'Bna',
        'uid': 'battle.net'})
    log(f'BOOTSTRAP {st}')
    st, r = req('POST', '/install/battle.net',
                {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': '',
                 'install_path': '/Applications', 'game_dir': '/Applications/Battle.net.app'})
    log(f'FORM {st}')
    form = r.get('form') if isinstance(r, dict) else None
    if not form:
        log('NO_FORM ' + json.dumps(r, ensure_ascii=False)[:250])
        return False
    form['finalized'] = True
    st, r = req('POST', '/install/battle.net', form)
    log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    return st == 200

def monitor(seconds=420):
    deadline = time.time() + seconds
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
            if any(t > 0 for t in tot):
                started = True
            if done and started:
                log('DOWNLOAD COMPLETE')
                return
        else:
            log(f'game poll {st}')
        st, agent = req('GET', '/agent')
        if st == 200:
            tok = agent.get('authorization', '')
            if tok:
                TOKEN[0] = str(tok)

if __name__ == '__main__':
    ok = install_chain()
    if ok:
        monitor(int(sys.argv[1]) if len(sys.argv) > 1 else 420)
PYEOF
nohup /usr/bin/python3 /tmp/ff22_win.py 420 >/tmp/ff22_out.log 2>&1 &
echo "ff22 pid=$!"
sleep 25
echo ===FF22_HEAD===
head -12 /tmp/ff22_out.log
echo ===PRODUCT_DB_HIDDEN===
strings /Users/Shared/Battle.net/Agent/.product.db 2>/dev/null | head -12
echo ===DONE===
