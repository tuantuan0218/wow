pkill -f 'ff22_win.py' 2>/dev/null
sleep 1
echo ===BUILD_INFO_CHECK===
sudo -n ls -la /Applications/Battle.net.app/.build.info /Users/Shared/Battle.net/Agent/.build.info 2>&1 | head -4
sudo -n cat /Applications/Battle.net.app/.build.info 2>/dev/null | head -8
echo ===WIPE_STATE===
sudo -n cp /Applications/Battle.net.app/.build.info /tmp/bi_app.bak 2>/dev/null
sudo -n cp /Users/Shared/Battle.net/Agent/.build.info /tmp/bi_agent.bak 2>/dev/null
sudo -n pkill -9 -f 'Agent.9922/Agent.app/Contents/MacOS/Agent' 2>/dev/null; echo "killagent rc=$?"
sleep 1
sudo -n cp /Users/Shared/Battle.net/Agent/product.db /Users/Shared/Battle.net/Agent/product.db.bak2_1650 2>/dev/null
sudo -n cp /Users/Shared/Battle.net/Agent/.product.db /Users/Shared/Battle.net/Agent/product.db
sudo -n rm -f /Applications/Battle.net.app/.build.info /Users/Shared/Battle.net/Agent/.build.info
echo "state wiped: build_info gone=$? "
sudo -n rm -f /tmp/agent_root.log
sudo -n nohup /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent --locale=zhCN --session=998877661100 >/tmp/agent_r23.log 2>&1 &
echo "agent pid=$!"
sleep 4
cat > /tmp/ff23_win.py <<'PYEOF'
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
            return e.code, {'raw': raw[:250]}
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
    for _ in range(12):
        st, agent = refresh_token()
        if st == 200:
            break
        time.sleep(2)
    log(f'GET /agent {st} body={json.dumps(agent, ensure_ascii=False)[:260]}')
    st, r = req('POST', '/register', {
        'instructions_patch_url': PATCH_URL,
        'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:200]}')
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
    log('form_keys=' + ','.join(sorted(form.keys()))[:200])
    form['finalized'] = True
    st, r = req('POST', '/install/battle.net', form)
    log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    return st == 200

def monitor(seconds=300):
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
                log('*** DOWNLOAD STARTED ***')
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
        monitor(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
PYEOF
nohup /usr/bin/python3 /tmp/ff23_win.py 300 >/tmp/ff23_out.log 2>&1 &
echo "ff23 pid=$!"
sleep 40
echo ===FF23_HEAD===
head -16 /tmp/ff23_out.log
echo ===DATA_SIZE===
sudo -n du -sh /Users/Shared/Battle.net/Agent/data 2>/dev/null
echo ===DONE===
