pkill -f 'ff34_win.py' 2>/dev/null
sleep 1
echo ===FULL_RESET===
sudo -n pkill -9 -f 'Battle.net-Setup' 2>/dev/null
sudo -n pkill -9 -f 'Battle.net.app/Contents/MacOS/Battle.net' 2>/dev/null
sudo -n pkill -9 -f 'Agent.9922/Agent.app/Contents/MacOS/Agent' 2>/dev/null
echo "killed all, rc=$?"
sleep 2
sudo -n cp /Users/Shared/Battle.net/Agent/.product.db /Users/Shared/Battle.net/Agent/product.db
echo "product.db reset (agent-only)"
sudo -n rm -f /tmp/agent_r35.log
sudo -n nohup /Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent --locale=zhCN --session=998877661100 >/tmp/agent_r35.log 2>&1 &
echo "agent relaunched"
sleep 6
NEWPORT=$(cat /Users/Shared/Battle.net/Agent/Agent.dat)
echo "new port=$NEWPORT"
echo ===CAPTURE_BOOT_CHAIN===
sudo -n tcpdump -i lo0 -A -s 0 port "$NEWPORT" >/tmp/cap12.txt 2>&1 &
sleep 2
nohup /Applications/Battle.net.app/Contents/MacOS/Battle.net --detected-region=US >/tmp/shell_f35.log 2>&1 &
echo "shell pid=$!"
sleep 30
sudo -n pkill tcpdump 2>/dev/null
sleep 1
echo ===CAP12_REQS===
grep -aoE '(GET|POST) /[a-z_./-]+ HTTP' /tmp/cap12.txt | sort | uniq -c | sort -rn | head -14
grep -aoE 'Authorization: [0-9]+' /tmp/cap12.txt | sort -u | head -3
grep -aoE 'pid: [0-9]+' /tmp/cap12.txt | sort -u | head -3
echo ===RUN_FF35===
cat > /tmp/ff35_win.py <<'PYEOF'
import json, re, urllib.request, urllib.error, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
PATCH_URL = 'https://us.version.battle.net/patch'

def call(token, pid, method='GET', path='/agent', body=None):
    H = {'Authorization': str(token), 'pid': str(pid), 'Content-Type': 'application/json'}
    r = urllib.request.Request('http://127.0.0.1:%s%s' % (PORT, path), method=method,
        data=json.dumps(body).encode() if body is not None else None, headers=H)
    try:
        resp = urllib.request.urlopen(r, timeout=25)
        raw = resp.read().decode()
        return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {'raw': raw[:250]}
    except Exception as ex:
        return -1, {'err': str(ex)[:80]}

TOK = ['']
PIDH = ['']

def req(method='GET', path='/agent', body=None):
    for _ in range(2):
        st, r = call(TOK[0], PIDH[0], method, path, body)
        if st == 401:
            st2, r2 = call(TOK[0], PIDH[0])
            if st2 == 200 and isinstance(r2, dict) and r2.get('authorization'):
                TOK[0] = str(r2['authorization'])
                continue
        return st, r
    return st, r

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}, flush=True)'.replace(', flush=True)', '') , flush=True) if False else print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def main():
    data = open('/tmp/cap12.txt', 'r', errors='replace').read()
    toks = sorted(set(re.findall(r'Authorization:\s*(\d{10,25})', data)))
    pids = sorted(set(re.findall(r'pid:\s*(\d+)', data)))
    log(f'cap12 tokens={toks[:3]} pids={pids[:3]}')
    posts = []
    for m in re.finditer(r'POST (/[\w./-]+) HTTP', data):
        chunk = data[m.start():m.start()+1800]
        am = re.search(r'Authorization:\s*(\d{10,25})', chunk)
        pm = re.search(r'pid:\s*(\d+)', chunk)
        bm = re.search(r'\r?\n\r?\n(\{.*?\})\s*\r?\n', chunk[:1500], re.S)
        posts.append({'path': m.group(1), 'auth': am.group(1) if am else '', 'pid': pm.group(1) if pm else '',
                      'body': bm.group(1) if bm else ''})
    for p in posts[:10]:
        log(f"POST {p['path']} auth={p['auth'][:14]}.. pid={p['pid']} body={p['body'][:90]}")
    if not toks:
        log('NO TOKEN IN CAP12')
        return
    # 用壳的 token/pid（它有 gamesession 注册会话）
    TOK[0] = toks[-1]
    PIDH[0] = pids[-1] if pids else ''
    st, r = req()
    log(f'GET /agent {st}')
    if st != 200:
        log('AUTH FAIL')
        return
    if isinstance(r, dict) and r.get('authorization'):
        TOK[0] = str(r['authorization'])
    # 完整安装链
    st, r = req('POST', '/register', {'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    st, r = req('POST', '/install', {'instructions_dataset': ['torrent', 'mac', 'battle.net', 'zhCN'], 'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna', 'uid': 'battle.net'})
    log(f'BOOTSTRAP {st}')
    st, r = req('POST', '/install/battle.net', {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''})
    log(f'FORM {st} {json.dumps(r, ensure_ascii=False)[:300]}')
    form = r.get('form') if isinstance(r, dict) else None
    if form:
        form['finalized'] = True
        st, r = req('POST', '/install/battle.net', form)
        log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:250]}')
    else:
        log('NO FORM - trying captured post bodies')
        for p in posts:
            if p['body']:
                try:
                    body = json.loads(p['body'])
                    body['finalized'] = True
                    st, r = req('POST', p['path'], body)
                    log(f"REPLAY {p['path']} -> {st} {json.dumps(r, ensure_ascii=False)[:200]}")
                except Exception:
                    pass
    deadline = time.time() + 300
    started = False
    peak = 0
    while time.time() < deadline:
        time.sleep(5)
        st, u = req('GET', '/update/battle.net')
        if st == 200:
            tot = u.get('update_bytes_total', [0, 0, 0])
            cur = u.get('update_bytes_current', [0, 0, 0])
            log(f'upd: cur={cur} tot={tot}')
            m = max([x for x in (tot if isinstance(tot, list) else [tot or 0]) if isinstance(x, (int, float))] or [0])
            peak = max(peak, m)
            if m > 0:
                started = True
                log('*** DOWNLOAD ACTIVE ***')
        st, g = req('GET', '/game/battle.net')
        if st == 200:
            tot = g.get('update_bytes_total', [0, 0, 0])
            done = g.get('background_download_complete', False)
            log(f'game: tot={tot} prog={g.get("background_download_progress", 0)} done={done}')
            m = max([x for x in (tot if isinstance(tot, list) else [tot or 0]) if isinstance(x, (int, float))] or [0])
            peak = max(peak, m)
            if m > 0:
                started = True
            if done and started:
                log('DOWNLOAD COMPLETE')
                return
    log(f'PEAK_TOT={peak}')

main()
PYEOF
nohup /usr/bin/python3 /tmp/ff35_win.py >/tmp/ff35_out.log 2>&1 &
echo "ff35 pid=$!"
sleep 50
echo ===FF35_HEAD===
head -30 /tmp/ff35_out.log
echo ===APP_SIZE===
du -sh /Applications/Battle.net.app 2>/dev/null
echo ===DONE===
