pkill -f 'ff28_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff29_win.py <<'PYEOF'
import json, re, urllib.request, urllib.error, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
TOK = ['']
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
    if st in (401, 405):
        st2, r2 = call(TOK[0], PIDH[0], 'GET', '/agent')
        if st2 == 200 and isinstance(r2, dict) and r2.get('authorization'):
            TOK[0] = str(r2['authorization'])
            st, r = call(TOK[0], PIDH[0], method, path, body)
    return st, r

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

def parse_cap8():
    try:
        data = open('/tmp/cap8.txt', 'r', errors='replace').read()
    except Exception as e:
        log(f'cap err {e}')
        return [], ''
    seq = []
    for m in re.finditer(r'(GET|POST) (/[\w./-]+) HTTP', data):
        chunk = data[m.start():m.start()+1800]
        body_m = re.search(r'\r?\n\r?\n(\{.*?\})\s*\r?\n', chunk[:1500], re.S)
        seq.append({'method': m.group(1), 'path': m.group(2),
                    'body': body_m.group(1) if body_m else ''})
    # 去重保序
    seen = set(); uniq = []
    for s in seq:
        k = (s['method'], s['path'], s['body'][:80])
        if k not in seen:
            seen.add(k); uniq.append(s)
    toks = sorted(set(re.findall(r'Authorization:\s*(\d{10,25})', data)))
    log('cap8 unique requests:')
    for s in uniq[:20]:
        log(f"  {s['method']} {s['path']} bodylen={len(s['body'])}")
        if s['body']:
            log(f"    body={s['body'][:180]}")
    return uniq, (toks[-1] if toks else '')

def main():
    uniq, tok = parse_cap8()
    TOK[0] = tok
    apid = agent_pid()
    for _ in range(10):
        st, agent = call(TOK[0], PIDH[0]) if TOK[0] else (-1, {})
        if st == 200:
            break
        PIDH[0] = apid
        st, agent = call(TOK[0], apid) if TOK[0] else (-1, {})
        if st == 200:
            break
        time.sleep(3)
    log(f'GET /agent {st} (token={TOK[0][:18]}.. pid={PIDH[0]})')
    if st == 200:
        log('agent=' + json.dumps(agent, ensure_ascii=False)[:260])
        if isinstance(agent, dict) and agent.get('authorization'):
            TOK[0] = str(agent['authorization'])
    # 先 GET /install/battle.net 看 form
    st, r = req('GET', '/install/battle.net')
    log(f'GET-INSTALL {st} {json.dumps(r, ensure_ascii=False)[:400]}')
    form = r.get('form') if isinstance(r, dict) else None
    if form:
        form['finalized'] = True
        st, r = req('POST', '/install/battle.net', form)
        log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:250]}')
    else:
        # POST 空表单触发
        st, r = req('POST', '/install/battle.net', {'language': ['zhCN'], 'shortcut': 'all', 'tome_torrent': ''})
        log(f'FORM-POST {st} {json.dumps(r, ensure_ascii=False)[:400]}')
        form = r.get('form') if isinstance(r, dict) else None
        if form:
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
nohup /usr/bin/python3 /tmp/ff29_win.py >/tmp/ff29_out.log 2>&1 &
echo "ff29 pid=$!"
sleep 40
echo ===FF29_HEAD===
head -24 /tmp/ff29_out.log
echo ===DONE===
