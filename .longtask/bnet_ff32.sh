pkill -f 'ff3[01]_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff32_win.py <<'PYEOF'
import json, urllib.request, urllib.error, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
PATCH_URL = 'https://us.version.battle.net/patch'

def agent_pid():
    try:
        out = subprocess.run(['pgrep', '-x', 'Agent'], capture_output=True, text=True, timeout=5).stdout.split()
        return out[0] if out else ''
    except Exception:
        return ''

def setup_pids():
    try:
        out = subprocess.run(['pgrep', '-f', 'Battle.net-Setup'], capture_output=True, text=True, timeout=5).stdout.split()
        return out
    except Exception:
        return []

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
    apid = agent_pid()
    spids = setup_pids()
    log(f'agent_pid={apid} setup_pids={spids}')
    cands = [('8891133864453271636', p) for p in ['5429', apid] + spids]
    working = None
    for t, p in cands:
        st, r = call(t, p)
        log(f'  try token={t[:16]}.. pid={p} -> {st}')
        if st == 200:
            working = (t, p)
            break
    if not working:
        log('NO AUTH')
        return
    TOK[0], PIDH[0] = working
    log(f'WORKING pid={PIDH[0]}')
    st, agent = req()
    if st == 200 and isinstance(agent, dict) and agent.get('authorization'):
        TOK[0] = str(agent['authorization'])
        log('token refreshed')
    st, r = req('POST', '/register', {'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    st, r = req('GET', '/version/battle.net')
    log(f'VERSION {st} ' + json.dumps({k: r.get(k) for k in ('current_version', 'local_version', 'playable', 'background_download_available')}, ensure_ascii=False)[:220] if isinstance(r, dict) else f'VERSION {st}')
    st, r = req('POST', '/update', {'priority': {'insert_at_head': False, 'value': 1100}, 'uid': 'battle.net'})
    log(f'POST /update {st} {json.dumps(r, ensure_ascii=False)[:250]}')
    deadline = time.time() + 240
    started = False
    peak = 0
    while time.time() < deadline:
        time.sleep(5)
        st, u = req('GET', '/update/battle.net')
        if st == 200:
            tot = u.get('update_bytes_total', [0, 0, 0])
            cur = u.get('update_bytes_current', [0, 0, 0])
            prog = u.get('progress', 0)
            log(f'upd: prog={prog} cur={cur} tot={tot} state={u.get("installed_state", u.get("state"))}')
            m = max([x for x in (tot if isinstance(tot, list) else [tot or 0]) if isinstance(x, (int, float))] or [0])
            peak = max(peak, m)
            if m > 0:
                started = True
                log('*** DOWNLOAD ACTIVE ***')
        st, game = req('GET', '/game/battle.net')
        if st == 200:
            tot = game.get('update_bytes_total', [0, 0, 0])
            prog = game.get('background_download_progress', 0)
            done = game.get('background_download_complete', False)
            log(f'game: prog={prog} tot={tot} done={done}')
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
nohup /usr/bin/python3 /tmp/ff32_win.py >/tmp/ff32_out.log 2>&1 &
echo "ff32 pid=$!"
sleep 45
echo ===FF32_HEAD===
head -26 /tmp/ff32_out.log
echo ===APP_DIR===
ls -la /Applications/ 2>/dev/null | grep -i battle
echo ===DONE===
