#!/usr/bin/env python3
# air_get.py — SFTP download from Air (same creds as air_ssh.py)
# usage: python air_get.py /tmp/eye_wow.png [local_path]
import sys, os
sys.path.insert(0, r'D:\tdsh\pymods')
import paramiko

HOST = '192.168.1.12'
USER = 'zhaozicheng'
KEY = r'C:\Users\Administrator\.ssh\id_ed25519'
PW = "kl;'"

remote = sys.argv[1] if len(sys.argv) > 1 else '/tmp/eye_wow.png'
local = sys.argv[2] if len(sys.argv) > 2 else os.path.join(r'D:\tdsh\wow\.longtask\swarm', os.path.basename(remote))

cli = paramiko.SSHClient()
cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
kw = dict(username=USER, timeout=45, banner_timeout=45, auth_timeout=45,
          look_for_keys=False, allow_agent=False)
try:
    cli.connect(HOST, key_filename=KEY, **kw)
except Exception as e:
    cli.connect(HOST, password=PW, **kw)
sftp = cli.open_sftp()
sftp.get(remote, local)
sftp.close()
cli.close()
print(f'OK {remote} -> {local} ({os.path.getsize(local)} bytes)')
