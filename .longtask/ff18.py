import json, urllib.request, urllib.error, hashlib, sys, time, subprocess

AGENTBIN = '/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'
AUTH0 = hashlib.sha256(AGENTBIN.encode()).hexdigest()
TOKEN = [AUTH0]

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

def req(method, path, body=None):
    port = get_port()
    pid = agent_pid()
    if not port or not pid:
        return -1, {}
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
            return e.code, {'raw': raw[:200]}
    except Exception as e:
        return -1, {'err': str(e)[:100]}

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def install_chain():
    st, agent = req('GET', '/agent')
    log(f'GET /agent {st}')
    tok = agent.get('authorization', '')
    if tok:
        TOKEN[0] = str(tok)
    st, r = req('POST', '/register', {
        'instructions_patch_url': 'https://cn.version.battlenet.com.cn/patch',
        'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:120]}')
    st, r = req('POST', '/install', {
        'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'],
        'instructions_patch_url': 'https://cn.version.battlenet.com.cn/patch',
        'instructions_product': 'Bna',
        'uid': 'battle.net'})
    log(f'BOOTSTRAP {st}')
    st, r = req('POST', '/install/battle.net',
                {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''})
    log(f'FORM {st}')
    form = r.get('form') if isinstance(r, dict) else None
    if not form:
        log('NO_FORM')
        return False
    form['finalized'] = True
    st, r = req('POST', '/install/battle.net', form)
    log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    return st == 200

def monitor(minutes=50):
    deadline = time.time() + minutes * 60
    last = 0
    while time.time() < deadline:
        time.sleep(3)
        st, game = req('GET', '/game/battle.net')
        if st == 200 and time.time() - last > 20:
            prog = game.get('background_download_progress', 0)
            cur = game.get('update_bytes_current', [0, 0, 0])
            tot = game.get('update_bytes_total', [0, 0, 0])
            done = game.get('background_download_complete', False)
            log(f'prog={prog} cur={cur} tot={tot} done={done}')
            last = time.time()
            if done:
                log('DOWNLOAD COMPLETE')
                return
        st, agent = req('GET', '/agent')
        tok = agent.get('authorization', '')
        if tok and str(tok) != TOKEN[0]:
            TOKEN[0] = str(tok)

if __name__ == '__main__':
    ok = install_chain()
    if ok:
        monitor(int(sys.argv[1]) if len(sys.argv) > 1 else 50)
