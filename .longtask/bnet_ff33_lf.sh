pkill -f 'ff32_win.py' 2>/dev/null
sleep 1
echo ===KILL_OLD_SETUPS===
sudo -n pkill -9 -f 'Battle.net-Setup' 2>/dev/null; echo "rc=$?"
sleep 1
NEWPORT=$(cat /Users/Shared/Battle.net/Agent/Agent.dat)
echo "agent port=$NEWPORT"
echo ===CAPTURE_NEW_SETUP===
sudo -n tcpdump -i lo0 -A -s 0 port "$NEWPORT" >/tmp/cap10.txt 2>&1 &
sleep 2
nohup /Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup --installpath="/Applications/Battle.net.app" >/tmp/setup_f33.log 2>&1 &
echo "new setup pid=$!"
sleep 25
sudo -n pkill tcpdump 2>/dev/null
sleep 1
echo ===CAP10_REQS===
grep -aoE '(GET|POST) /[a-z_./-]+ HTTP' /tmp/cap10.txt | sort | uniq -c | sort -rn | head -12
echo ===CAP10_AUTH===
grep -aoE 'Authorization: [0-9]+' /tmp/cap10.txt | sort -u | head -3
grep -aoE 'pid: [0-9]+' /tmp/cap10.txt | sort -u | head -3
echo ===RUN_FF33===
cat > /tmp/ff33_win.py <<'PYEOF'
import json, re, urllib.request, urllib.error, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
PATCH_URL = 'https://us.version.battle.net/patch'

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
            return e.code, {'raw': raw[:250]}
    except Exception as ex:
        return -1, {'err': str(ex)[:80]}

TOK = ['']
PIDH = ['']

def req(method='GET', path='/agent', body=None):
    st, r = call(TOK[0], PIDH[0], method, path, body)
    if st == 401:
        st2, r2 = call(TOK[0], PIDH[0])
        if st2 == 200 and isinstance(r2, dict) and r2.get('authorization'):
            TOK[0] = str(r2['authorization'])
            st, r = call(TOK[0], PIDH[0], method, path, body)
    return st, r

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def main():
    data = open('/tmp/cap10.txt', 'r', errors='replace').read()
    toks = sorted(set(re.findall(r'Authorization:\s*(\d{10,25})', data)))
    pids = sorted(set(re.findall(r'pid:\s*(\d+)', data)))
    log(f'cap10 tokens={toks[:3]} pids={pids[:3]}')
    posts = []
    for m in re.finditer(r'POST (/[\w./-]+) HTTP', data):
        chunk = data[m.start():m.start()+1800]
        bm = re.search(r'\r?\n\r?\n(\{.*?\})\s*\r?\n', chunk[:1500], re.S)
        posts.append((m.group(1), bm.group(1) if bm else ''))
    log(f'POSTs found: {[(p, b[:60]) for p, b in posts[:8]]}')
    if not toks:
        log('NO TOKEN IN CAP10')
        return
    TOK[0] = toks[-1]
    PIDH[0] = pids[-1] if pids else ''
    st, r = req()
    log(f'GET /agent {st}')
    if st != 200:
        log('auth fail')
        return
    if isinstance(r, dict) and r.get('authorization'):
        TOK[0] = str(r['authorization'])
    # 复刻 Setup 的 POST 序列
    for path, body_s in posts:
        try:
            body = json.loads(body_s) if body_s else {}
        except Exception:
            body = {}
        st, r = req('POST', path, body)
        log(f'REPLAY POST {path} -> {st} {json.dumps(r, ensure_ascii=False)[:200]}')
        if path == '/install/battle.net' and isinstance(r, dict) and r.get('form'):
            form = r['form']
            form['finalized'] = True
            st, r = req('POST', '/install/battle.net', form)
            log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:250]}')
    deadline = time.time() + 240
    started = False
    peak = 0
    while time.time() < deadline:
        time.sleep(5)
        st, u = req('GET', '/update/battle.net')
        if st == 200:
            tot = u.get('update_bytes_total', [0, 0, 0])
            cur = u.get('update_bytes_current', [0, 0, 0])
            log(f'upd: cur={cur} tot={tot} prog={u.get("progress", 0)}')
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
nohup /usr/bin/python3 /tmp/ff33_win.py >/tmp/ff33_out.log 2>&1 &
echo "ff33 pid=$!"
sleep 45
echo ===FF33_HEAD===
head -26 /tmp/ff33_out.log
echo ===APP_DIR===
ls -la /Applications/ 2>/dev/null | grep -i battle
echo ===DONE===
