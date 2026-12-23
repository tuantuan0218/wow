echo ===BACKUP_AND_WIPE===
sudo -n cp /Users/Shared/Battle.net/Agent/product.db /Users/Shared/Battle.net/Agent/product.db.bak_20261223_163x 2>/dev/null; echo "backup rc=$?"
sudo -n pkill -9 -f 'Agent.9922/Agent.app/Contents/MacOS/Agent' 2>/dev/null; echo "kill rc=$?"
sleep 1
sudo -n rm -f /Users/Shared/Battle.net/Agent/product.db
echo "wiped, exists: $(ls /Users/Shared/Battle.net/Agent/product.db 2>/dev/null | wc -l)"
echo ===RELAUNCH_AGENT===
sudo -n nohup /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent --locale=zhCN --session=998877661100 >/tmp/agent_root.log 2>&1 &
echo "agent pid=$!"
sleep 4
cat > /tmp/ff20_win.py <<'PYEOF'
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

def req(method, path, body=None):
    for attempt in range(2):
        port = get_port()
        pid = agent_pid()
        if not port or not pid:
            time.sleep(1)
            continue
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
                parsed = json.loads(raw)
            except Exception:
                parsed = {'raw': raw[:200]}
            if e.code == 401 and attempt == 0:
                TOKEN[0] = AUTH0
                continue
            return e.code, parsed
        except Exception as ex:
            return -1, {'err': str(ex)[:100]}
    return -1, {'err': 'no port/pid after retries'}

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def install_chain():
    for _ in range(10):
        st, agent = req('GET', '/agent')
        if st == 200:
            break
        time.sleep(2)
    log(f'GET /agent {st}')
    if st == 200:
        log('agent_body=' + json.dumps(agent, ensure_ascii=False)[:300])
        tok = agent.get('authorization', '')
        if tok:
            TOKEN[0] = str(tok)
    st, r = req('POST', '/register', {
        'instructions_patch_url': PATCH_URL,
        'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:150]}')
    st, r = req('POST', '/install', {
        'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'],
        'instructions_patch_url': PATCH_URL,
        'instructions_product': 'Bna',
        'uid': 'battle.net'})
    log(f'BOOTSTRAP {st}')
    st, r = req('POST', '/install/battle.net',
                {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''})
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
echo ===RUN_FF20===
nohup /usr/bin/python3 /tmp/ff20_win.py 420 >/tmp/ff20_out.log 2>&1 &
echo "ff20 pid=$!"
sleep 30
echo ===FF20_HEAD===
head -10 /tmp/ff20_out.log
echo ===DONE===
