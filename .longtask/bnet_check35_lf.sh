sleep 80
echo ===FF35_TAIL===
tail -12 /tmp/ff35_out.log
echo ===OPS_LOG===
tail -14 $(ls -t /Users/Shared/Battle.net/Agent/Agent.9922/Logs/Operations-*.log | head -1) 2>/dev/null | cut -c1-200
echo ===GAME_STATE===
/usr/bin/python3 - <<'PYEOF'
import json, urllib.request, subprocess
PORT=open('/Users/Shared/Battle.net/Agent/Agent.dat').read().strip()
out=subprocess.run(['pgrep','-f','Agent.9922/Agent.app/Contents/MacOS/Agent'],capture_output=True,text=True).stdout.split()
PID=out[0] if out else ''
r=urllib.request.Request('http://127.0.0.1:%s/game/battle.net'%PORT, headers={'Authorization':'16440160844395768284','pid':PID})
try:
    resp=urllib.request.urlopen(r,timeout=10)
    d=json.loads(resp.read().decode())
    print('game:', json.dumps({k:d.get(k) for k in ('installed_state','background_download_progress','background_download_complete','update_bytes_current','update_bytes_total','version','playable')}, ensure_ascii=False))
except Exception as e:
    print('ERR', type(e).__name__, getattr(e,'code',''), str(e)[:100])
PYEOF
echo ===APP_SIZE===
du -sh /Applications/Battle.net.app 2>/dev/null
ls /Applications/Battle.net.app/Contents/ 2>/dev/null
echo ===DATA_SIZE===
sudo -n du -sh /Users/Shared/Battle.net/Agent/data 2>/dev/null
echo ===DONE===
