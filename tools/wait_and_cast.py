# -*- coding: utf-8 -*-
# wait_and_cast.py — 角色上线自动施法验收（纯 Python 看门狗）
import json, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def game_pid():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe'],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if 'Wow.exe' in line:
            return int(line.split()[1])
    return None

print('监控角色上线...', flush=True)
while True:
    pid = game_pid()
    if pid is None:
        print('游戏未运行，15s 后重查', flush=True)
        time.sleep(15)
        continue
    try:
        d = json.load(open(r'D:\tdsh\wow\tools\aura_data.json'))
        online = d.get('pid') == pid and (d.get('count') or 0) > 0
    except Exception:
        online = False
    if online:
        print(f'=== 角色在线（PID={pid}）！执行施法验收 CastSpellByID(1006) ===', flush=True)
        r = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\hook_msg_call.py',
                            str(pid), '0x7ff7c05b65e0', '1006', '1', 'CastSpellByID'],
                           capture_output=True, text=True)
        print(r.stdout[-1500:], flush=True)
        if r.returncode != 0:
            print('STDERR:', r.stderr[-500:], flush=True)
        break
    time.sleep(10)
print('[看门狗结束]', flush=True)
