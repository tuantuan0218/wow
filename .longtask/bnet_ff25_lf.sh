pkill -f 'ff2[0-9]_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff25_win.py <<'PYEOF'
import json, re, urllib.request, urllib.error, hashlib, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
AUTH0 = hashlib.sha256('/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'.encode()).hexdigest()
TOKEN = [AUTH0]
PID = ['']

def agent_pid():
    try:
        out = subprocess.run(['pgrep', '-x', 'Agent'], capture_output=True, text=True, timeout=5).stdout.split()
        return out[0] if out else ''
    except Exception:
        return ''

def raw_req(method, path, body, headers_extra):
    pid = agent_pid() or PID[0]
    H = {'Authorization': TOKEN[0], 'pid': pid, 'Content-Type': 'application/json'}
    H.update(headers_extra or {})
    r = urllib.request.Request('http://127.0.0.1:%s%s' % (PORT, path), method=method,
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
    st, agent = raw_req('GET', '/agent', None, None)
    if st == 200 and isinstance(agent, dict):
        tok = agent.get('authorization', '')
        if tok:
            TOKEN[0] = str(tok)
    return st, agent

def req(method, path, body=None):
    st, r = raw_req(method, path, body, None)
    if st == 401:
        refresh_token()
        st, r = raw_req(method, path, body, None)
    return st, r

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def parse_capture(path='/tmp/cap6.txt'):
    try:
        data = open(path, 'r', errors='replace').read()
    except Exception as e:
        log(f'cap read err {e}')
        return None, None
    # 找所有 POST /install/battle.net 块
    blocks = []
    for m in re.finditer(r'POST /install/battle\.net HTTP/1\.1', data):
        chunk = data[m.start():m.start()+2500]
        auth = re.search(r'Authorization:\s*(\S+)', chunk)
        pid = re.search(r'pid:\s*(\d+)', chunk)
        body = re.search(r'\r?\n\r?\n(\{.*?\})\s*$', chunk[:1600], re.S)
        blocks.append({
            'auth': auth.group(1) if auth else '',
            'pid': pid.group(1) if pid else '',
            'body': body.group(1) if body else '',
            'raw_head': chunk[:300].replace('\n', '|')[:280],
        })
    log(f'found {len(blocks)} POST blocks')
    for b in blocks[-3:]:
        log(f"  auth={b['auth'][:22]}.. pid={b['pid']} bodylen={len(b['body'])}")
        if not b['body']:
            log(f"  raw_head={b['raw_head']}")
    return (blocks[-1] if blocks else None), blocks

def main():
    blk, blocks = parse_capture()
    st, agent = refresh_token()
    log(f'GET /agent {st}')
    if st == 200:
        log('agent_body=' + json.dumps(agent, ensure_ascii=False)[:280])
    if blk and blk['auth']:
        TOKEN[0] = blk['auth']
        PID[0] = blk['pid']
        log(f'using captured token={TOKEN[0][:20]}.. pid={PID[0]}')
        body = None
        if blk['body']:
            try:
                body = json.loads(blk['body'])
            except Exception:
                body = None
        if body is None:
            body = {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''}
        body['finalized'] = True
        st, r = req('POST', '/install/battle.net', body)
        log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:250]}')
        if st != 200:
            log('fallback: standard chain')
            st, r = req('POST', '/register', {'instructions_patch_url': 'https://us.version.battle.net/patch', 'instructions_product': 'Bna'})
            log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:180]}')
            st, r = req('POST', '/install', {'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'], 'instructions_patch_url': 'https://us.version.battle.net/patch', 'instructions_product': 'Bna', 'uid': 'battle.net'})
            log(f'BOOTSTRAP {st}')
            st, r = req('POST', '/install/battle.net', {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': '', 'install_path': '/Applications', 'game_dir': '/Applications/Battle.net.app'})
            log(f'FORM {st}')
            form = r.get('form') if isinstance(r, dict) else None
            if form:
                form['finalized'] = True
                st, r = req('POST', '/install/battle.net', form)
                log(f'FINAL2 {st} {json.dumps(r, ensure_ascii=False)[:250]}')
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
            if any(t > 0 for t in tot):
                started = True
                log('*** DOWNLOAD STARTED ***')
            if done and started:
                log('DOWNLOAD COMPLETE')
                return
        else:
            log(f'game poll {st}')
        st, agent = req('GET', '/agent')
        if st == 200 and isinstance(agent, dict):
            tok = agent.get('authorization', '')
            if tok:
                TOKEN[0] = str(tok)

main()
PYEOF
nohup /usr/bin/python3 /tmp/ff25_win.py >/tmp/ff25_out.log 2>&1 &
echo "ff25 pid=$!"
sleep 30
echo ===FF25_HEAD===
head -18 /tmp/ff25_out.log
echo ===DONE===
