echo ===KILL_FF18===
pkill -f 'python3 /tmp/ff18.py' 2>/dev/null; echo "ff18 rc=$?"
sudo -n pkill -f 'while true; do curl -s -m 2 http://127.0.0.1:49408' 2>/dev/null
sleep 1
cat > /tmp/BNET_COORD.txt <<'EOF'
[16:2x Windows lead 接管说明]
- ff18(cn源)判死: OP_UPDATE完成但tot=[0,0,0], cn.version.battlenet.com.cn无数据
- 突破实证(09:2x): region=US时480MB正常下载
- ff19_win.py已启动: 全链路同ff18, patch_url换US源
- monitor由ff19接管, 请勿并发打Agent API(token互踩401)
- 旧keepalive(49408)已清
EOF
cat > /tmp/ff19_win.py <<'PYEOF'
import json, urllib.request, urllib.error, hashlib, sys, time, subprocess

AGENTBIN = '/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'
TOKEN = [hashlib.sha256(AGENTBIN.encode()).hexdigest()]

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
            return e.code, {'raw': raw[:200]}
    except Exception as e:
        return -1, {'err': str(e)[:100]}

def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)

PATCH_URL = 'https://us.version.battle.net/patch'

def install_chain():
    st, agent = req('GET', '/agent')
    log(f'GET /agent {st}')
    if st == 200:
        log('agent_body=' + json.dumps(agent, ensure_ascii=False)[:400])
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
        log('NO_FORM ' + json.dumps(r, ensure_ascii=False)[:200])
        return False
    form['finalized'] = True
    st, r = req('POST', '/install/battle.net', form)
    log(f'FINAL {st} {json.dumps(r, ensure_ascii=False)[:200]}')
    return st == 200

def monitor(seconds=180):
    deadline = time.time() + seconds
    while time.time() < deadline:
        time.sleep(5)
        st, game = req('GET', '/game/battle.net')
        if st == 200:
            prog = game.get('background_download_progress', 0)
            cur = game.get('update_bytes_current', [0, 0, 0])
            tot = game.get('update_bytes_total', [0, 0, 0])
            done = game.get('background_download_complete', False)
            log(f'prog={prog} cur={cur} tot={tot} done={done}')
            if done:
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
        monitor(int(sys.argv[1]) if len(sys.argv) > 1 else 180)
PYEOF
echo ===RUN_FF19===
nohup /usr/bin/python3 /tmp/ff19_win.py 240 >/tmp/ff19_out.log 2>&1 &
echo "ff19 pid=$!"
sleep 25
echo ===FF19_HEAD===
head -12 /tmp/ff19_out.log
echo ===DONE===
