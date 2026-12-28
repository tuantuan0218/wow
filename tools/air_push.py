#!/usr/bin/env python3
# air_push.py — sftp push local path/dir -> 艾尔 remote path
# 用法: python air_push.py <local file or dir> <remote path>
#   local dir -> remote dir (递归, mkdir -p 语义)
import sys, os, stat
sys.path.insert(0, r'D:\tdsh\pymods')
import paramiko

HOST, PORT, USER = '192.168.1.5', 22, 'zhaozicheng'  # 2026-12-28 IP 漂移跟进(.12→.5)，与 air_ssh.py 同步
KEY = r'C:\Users\Administrator\.ssh\id_ed25519'


def connect():
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        cli.connect(HOST, port=PORT, username=USER, key_filename=KEY,
                    look_for_keys=False, allow_agent=False, timeout=45)
    except Exception as e:
        print(f'[key auth failed: {e}; try password]', file=sys.stderr)
        cli.connect(HOST, port=PORT, username=USER,
                    password="kl;'", look_for_keys=False,
                    allow_agent=False, timeout=45)
    cli.get_transport().set_keepalive(15)
    return cli


def run_mkdir(cli, rdir):
    _, o, e = cli.exec_command("mkdir -p '" + rdir + "' && test -d '" + rdir + "'")
    rc = o.channel.recv_exit_status()
    if rc != 0:
        raise RuntimeError('mkdir -p failed: ' + rdir + ' :: ' + e.read().decode('utf-8', 'replace'))


def push(cli, sftp, lpath, rpath):
    if os.path.isdir(lpath):
        run_mkdir(cli, rpath)
        for name in sorted(os.listdir(lpath)):
            push(cli, sftp, os.path.join(lpath, name), rpath + '/' + name)
    else:
        run_mkdir(cli, rpath.rsplit('/', 1)[0])
        sftp.put(lpath, rpath)
        sftp.chmod(rpath, 0o644)
        print('pushed', lpath, '->', rpath, os.path.getsize(lpath), 'B')


if __name__ == '__main__':
    lp, rp = sys.argv[1], sys.argv[2]
    cli = connect()
    sftp = cli.open_sftp()
    try:
        push(cli, sftp, lp, rp)
        print('DONE')
    finally:
        sftp.close()
        cli.close()
