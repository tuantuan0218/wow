#!/usr/bin/env python3
import os, time, subprocess
SSH=r'D:\Git\usr\bin\ssh.exe'
def sh(args):
    r=subprocess.run([SSH]+args, capture_output=True, text=True, timeout=60)
    return (r.stdout+r.stderr).strip()
while True:
    lines=[f'[{time.strftime("%m-%d %H:%M:%S")}]']
    pw=r'D:\tdsh\plaintext_wav'
    fl=os.listdir(pw) if os.path.isdir(pw) else []
    lines.append(f'  plaintext: {fl if fl else "none"}')
    try:
        r=sh(['-o','ConnectTimeout=8','-o','StrictHostKeyChecking=accept-new',
              'zhaozicheng@air','pgrep -f Battle.net-Setup | wc -l; du -sk /Applications/Battle.net.app 2>/dev/null | cut -f1'])
        p=r.split()
        lines.append(f'  mac: setup={p[0] if p else "?"} app={p[1] if len(p)>1 else "?"}KB')
    except Exception as e:
        lines.append(f'  mac: ERR {e}')
    gz=os.path.getsize(r'D:\tdsh\recover_260626.tar.gz') if os.path.exists(r'D:\tdsh\recover_260626.tar.gz') else 0
    lines.append(f'  recover={gz:,}B')
    try:
        av=open(r'D:\tdsh\autovet.log').read().strip().split('\n')[-1]
        lines.append(f'  autovet: {av}')
    except Exception: pass
    open(r'D:\tdsh\sw_status.txt','a').write('\n'.join(lines)+'\n')
    time.sleep(300)
