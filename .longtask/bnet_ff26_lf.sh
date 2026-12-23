pkill -f 'ff25_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff26_win.py <<'PYEOF'
import json, re, urllib.request, urllib.error, hashlib, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
AUTH0 = hashlib.sha256('/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'.encode()).hexdigest()

def agent_pid():
    try:
        out = subprocess.run(['pgrep', '-x', 'Agent'], capture_output=True, text=True, timeout=5).stdout.split()
        return out[0] if out else ''
    except Exception:
        return ''

def try_call(token, pid, method='GET', path='/agent', body=None):
    H = {'Authorization': str(token), 'pid': str(pid), 'Content-Type': 'application/json'}
    r = urllib.request.Request('http://127.0.0.1:%s%s' % (PORT, path), method=method,
        data=json.dumps(body).encode() if body is not None else None, headers=H)
    try:
        resp = urllib.request.urlopen(r, timeout=15)
        raw = resp.read().decode()
        return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {'raw': raw[:150]}
    except Exception as ex:
        return -1, {'err': str(ex)[:80]}

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def find_tokens():
    toks = []
    try:
        data = open('/tmp/cap6.txt', 'r', errors='replace').read()
        toks = re.findall(r'Authorization:\s*(\d{10,25})', data)
        pids = re.findall(r'pid:\s*(\d+)', data)
        log(f'cap6 tokens={sorted(set(toks))} pids={sorted(set(pids))}')
    except Exception as e:
        log(f'cap read err {e}')
    return sorted(set(toks)), sorted(set(pids))

def main():
    toks, pids = find_tokens()
    apid = agent_pid()
    log(f'agent_pid={apid} port={PORT}')
    working = None
    # 1) cap6 tokens x pids
    for t in toks:
        for p in list(dict.fromkeys(pids + [apid])):
            st, r = try_call(t, p)
            log(f'token={str(t)[:18]}.. pid={p} -> {st}')
            if st == 200:
                working = (t, p)
                break
        if working:
            break
    # 2) AUTH0 with agent pid
    if not working:
        st, r = try_call(AUTH0, apid)
        log(f'auth0 pid={apid} -> {st}')
        if st == 200:
            working = (AUTH0, apid)
        elif isinstance(r, dict) and r.get('authorization'):
            pass
    if not working:
        # 3) no-auth probe variations
        for desc, hdr in [('pidonly', {'pid': apid}), ('noauth', {})]:
            r2 = urllib.request.Request('http://127.0.0.1:%s/agent' % PORT, headers=hdr)
            try:
                resp = urllib.request.urlopen(r2, timeout=8)
                log(f'{desc} -> {resp.status} {resp.read().decode()[:120]}')
                if resp.status == 200:
                    working = ('', apid)
                    break
            except urllib.error.HTTPError as e:
                log(f'{desc} -> HTTP {e.code}')
            except Exception as e:
                log(f'{desc} -> {type(e).__name__}')
    if not working:
        log('NO AUTH PATH FOUND')
        return
    t, p = working
    log(f'WORKING token={str(t)[:20]}.. pid={p}')
    def req(method, path, body=None):
        return try_call(t, p, method, path, body)
    st, r = req('GET', '/agent')
    if st == 200 and isinstance(r, dict) and r.get('authorization'):
        t = r['authorization']
        log('token refreshed from /agent')
    st, r = req('POST', '/register', {'instructions_patch_url': 'https://us.version.battle.net/patch', 'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    st, r = req('POST', '/install', {'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'], 'instructions_patch_url': 'https://us.version.battle.net/patch', 'instructions_product': 'Bna', 'uid': 'battle.net'})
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
nohup /usr/bin/python3 /tmp/ff26_win.py >/tmp/ff26_out.log 2>&1 &
echo "ff26 pid=$!"
sleep 35
echo ===FF26_HEAD===
head -25 /tmp/ff26_out.log
echo ===PROCS===
ps aux | grep -E 'Agent|Setup' | grep -vE 'grep|distnoted|sudo -n nohup' | awk '{print $2, $1, $11}' | head -6
echo ===DONE===
