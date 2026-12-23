pkill -f 'ff29_win.py' 2>/dev/null
sleep 1
cat > /tmp/ff30_win.py <<'PYEOF'
import json, urllib.request, urllib.error, sys, time, subprocess

PORT = open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
TOK = ['13518215944678752145']
PIDH = ['5429']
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
            return e.code, {'raw': raw[:200]}
    except Exception as ex:
        return -1, {'err': str(ex)[:80]}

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
    st, agent = req()
    log(f'GET /agent {st}')
    if st == 200:
        log('agent=' + json.dumps(agent, ensure_ascii=False)[:240])
        if isinstance(agent, dict) and agent.get('authorization'):
            TOK[0] = str(agent['authorization'])
    st, r = req('POST', '/register', {'instructions_patch_url': PATCH_URL, 'instructions_product': 'Bna'})
    log(f'REGISTER {st} {json.dumps(r, ensure_ascii=False)[:160]}')
    st, r = req('GET', '/gamesession', None)
    log(f'GAMESESSION {st} {json.dumps(r, ensure_ascii=False)[:160]}')
    st, r = req('POST', '/version', {'uid': 'battle.net'})
    log(f'POST /version {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    st, r = req('GET', '/version/battle.net')
    log(f'GET /version/battle.net {st} {json.dumps(r, ensure_ascii=False)[:300]}')
    st, r = req('POST', '/update', {'priority': {'insert_at_head': False, 'value': 1100}, 'uid': 'battle.net'})
    log(f'POST /update {st} {json.dumps(r, ensure_ascii=False)[:250]}')
    deadline = time.time() + 300
    started = False
    while time.time() < deadline:
        time.sleep(5)
        st, u = req('GET', '/update/battle.net')
        if st == 200:
            tot = u.get('update_bytes_total', u.get('total_bytes', [0, 0, 0]))
            cur = u.get('update_bytes_current', u.get('current_bytes', [0, 0, 0]))
            prog = u.get('progress', u.get('update_progress', 0))
            log(f'upd: prog={prog} cur={cur} tot={tot} state={u.get("installed_state", u.get("state"))}')
            if any(x > 0 for x in (tot if isinstance(tot, list) else [tot])):
                started = True
                log('*** DOWNLOAD STARTED ***')
        st, game = req('GET', '/game/battle.net')
        if st == 200:
            prog = game.get('background_download_progress', 0)
            cur = game.get('update_bytes_current', [0, 0, 0])
            tot = game.get('update_bytes_total', [0, 0, 0])
            done = game.get('background_download_complete', False)
            log(f'game: prog={prog} cur={cur} tot={tot} done={done}')
            if any(x > 0 for x in tot):
                started = True
                log('*** GAME DOWNLOAD STARTED ***')
            if done and started:
                log('DOWNLOAD COMPLETE')
                return

main()
PYEOF
nohup /usr/bin/python3 /tmp/ff30_win.py >/tmp/ff30_out.log 2>&1 &
echo "ff30 pid=$!"
sleep 40
echo ===FF30_HEAD===
head -22 /tmp/ff30_out.log
echo ===DATA_SIZE===
sudo -n du -sh /Users/Shared/Battle.net/Agent/data 2>/dev/null
echo ===DONE===
