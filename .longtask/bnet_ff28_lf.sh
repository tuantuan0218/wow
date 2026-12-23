pkill -f 'ff27_win.py' 2>/dev/null
sleep 1
echo ===PATCH_DB===
sudo -n cp /Users/Shared/Battle.net/Agent/product.db.bak2_1650 /Users/Shared/Battle.net/Agent/product.db
sudo -n /usr/bin/python3 - <<'PYEOF'
p = '/Users/Shared/Battle.net/Agent/product.db'
d = open(p, 'rb').read()
n = d.count(b'2.54.2.18141')
d2 = d.replace(b'2.54.2.18141', b'2.54.2.18068')
open(p, 'wb').write(d2)
print(f'patched {n} occurrence(s), size {len(d)} -> {len(d2)}')
PYEOF
echo "patch rc=$?"
echo ===RESTART_AGENT===
sudo -n pkill -9 -f 'Agent.9922/Agent.app/Contents/MacOS/Agent' 2>/dev/null; echo "kill rc=$?"
sleep 1
sudo -n nohup /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent --locale=zhCN --session=998877661100 >/tmp/agent_r28.log 2>&1 &
echo "relaunch done"
sleep 6
cat /Users/Shared/Battle.net/Agent/Agent.dat; echo
echo ===CAPTURE===
NEWPORT=$(cat /Users/Shared/Battle.net/Agent/Agent.dat)
sudo -n tcpdump -i lo0 -A -s 0 port "$NEWPORT" >/tmp/cap8.txt 2>&1 &
TPID=$!
sleep 14
sudo -n pkill tcpdump 2>/dev/null
sleep 1
echo ===CAP8_TOKENS===
grep -aoE 'Authorization: [0-9]+' /tmp/cap8.txt | sort -u | head -3
grep -aoE 'pid: [0-9]+' /tmp/cap8.txt | sort -u | head -3
echo ===RUN_FF28===
cat > /tmp/ff28_win.py <<'PYEOF'
import json, re, urllib.request, urllib.error, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
TOK = ['']
PIDH = ['']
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

def grab_token():
    try:
        data = open('/tmp/cap8.txt', 'r', errors='replace').read()
        toks = sorted(set(re.findall(r'Authorization:\s*(\d{10,25})', data)))
        pids = sorted(set(re.findall(r'pid:\s*(\d+)', data)))
        log(f'cap8 tokens={toks[:3]} pids={pids[:3]}')
        return (toks[-1] if toks else ''), (pids[-1] if pids else '')
    except Exception as e:
        log(f'cap err {e}')
        return '', ''

def main():
    t, p = grab_token()
    apid = agent_pid()
    if not t:
        t, p = '', apid
    TOK[0], PIDH[0] = t, p
    for _ in range(12):
        st, agent = req()
        if st == 200:
            break
        time.sleep(3)
    log(f'GET /agent {st}')
    if st != 200:
        log('AGENT AUTH FAILED, abort')
        return
    log('agent=' + json.dumps(agent, ensure_ascii=False)[:280])
    if isinstance(agent, dict) and agent.get('authorization'):
        TOK[0] = str(agent['authorization'])
    st, r = req('POST', '/register', {'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:220]}')
    uri = r.get('response_uri', '') if isinstance(r, dict) else ''
    if 'locate' in uri:
        log('STILL LOCATE - patch failed or hash rejected')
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
nohup /usr/bin/python3 /tmp/ff28_win.py >/tmp/ff28_out.log 2>&1 &
echo "ff28 pid=$!"
sleep 35
echo ===FF28_HEAD===
head -16 /tmp/ff28_out.log
echo ===DATA_SIZE===
sudo -n du -sh /Users/Shared/Battle.net/Agent/data 2>/dev/null
echo ===DONE===
