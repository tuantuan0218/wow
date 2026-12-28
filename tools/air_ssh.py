#!/usr/bin/env python3
# air_ssh.py — paramiko 直连艾尔 (绕开 msys ssh 共享段崩溃)
# 用法: python air_ssh.py '远程命令'  ; 退出码=远端退出码
import sys
import os
import socket
import time
sys.path.insert(0, r'D:\tdsh\pymods')
import paramiko
try:
    import paramiko.ssh_exception as _sse
except ImportError:
    _sse=None

HOST = '192.168.1.5'  # 2026-12-29 00:5x 实测连通(uptime 正常)。注: 艾尔 IP 漂移史 12→5→13→(5/10 均有响应, .5=Wi-Fi 随机 MAC 7a:58:e0:d5:ca:0f, .10=实体 MAC 7c:c3:85:84:20:f3 但 OpenSSH 立断身份未证); OpenSSH 客户端连它会怪异失败, 一律走本脚本(paramiko)。若超时先 arp -a 对 MAC 重定位再改此行
PORT = 22
USER = 'zhaozicheng'
KEY = r'C:\Users\Administrator\.ssh\id_ed25519'
# 密码不硬编码（安全审查令）：从 .longtask/_vnc_pw.txt 读标 ssh_pw= 的行或第3行；
# 该文件已在 .gitignore，永不入库。
_PW_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        '.longtask', '_vnc_pw.txt')


def _load_pw():
    pw = os.environ.get('AIR_SSH_PW', '').strip()
    if pw:
        return pw
    with open(_PW_FILE, 'r', encoding='utf-8') as f:
        lines = [ln.strip() for ln in f.read().splitlines()]
    for ln in lines:
        if ln.startswith('ssh_pw='):
            return ln.split('=', 1)[1]
    if len(lines) >= 3 and lines[2]:
        return lines[2]  # 约定: 第3行=ssh 账户密码
    raise IOError(f'[air_ssh] ssh 密码为空：请写入 {_PW_FILE} 第3行或设 AIR_SSH_PW')


def connect():
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kw = dict(username=USER, timeout=45, banner_timeout=45, auth_timeout=45,
              look_for_keys=False, allow_agent=False)
    last = None
    for attempt in range(4):  # iter244: 裸 IP 绕开解析器 + 瞬断退避重试
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # 纯 syscall 直连，不经 getaddrinfo
            sock.settimeout(45)
            sock.connect((HOST, PORT))
            kw['sock'] = sock
            try:
                cli.connect(HOST, port=PORT, key_filename=KEY, **kw)
            except _sse.AuthenticationException as e:
                print(f'[key auth failed: {e}; try password]', file=sys.stderr)
                cli.connect(HOST, port=PORT, password=_load_pw(), **kw)
            break
        except (socket.gaierror, OSError, EOFError) + ((_sse.SSHException,) if _sse else ()) as e:
            last = e
            if attempt < 3:
                time.sleep([5, 15, 30][attempt])
                continue
            raise
    try:
        cli.get_transport().set_keepalive(15)  # 半死连接快速失败，不吊满 exec timeout
    except Exception:
        pass
    return cli


def run(cmd, timeout=180):
    cli = connect()
    try:
        _, o, e = cli.exec_command(cmd, timeout=timeout)
        out = o.read().decode('utf-8', 'replace')
        err = e.read().decode('utf-8', 'replace')
        rc = o.channel.recv_exit_status()
        return rc, out, err
    finally:
        cli.close()


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'uptime'
    if len(sys.argv) > 2:
        hp = sys.argv[2]
        if ':' in hp:
            HOST, pt = hp.rsplit(':', 1)
            PORT = int(pt)
        else:
            HOST = hp
    rc, out, err = run(cmd)
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # iter149: GBK 控制台打不出 U+FFFD 会整条丢输出
    except Exception:
        pass
    sys.stdout.write(out)
    if err.strip():
        try:
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')  # iter149: 同 stdout
        except Exception:
            pass
        sys.stderr.write('[stderr] ' + err)
    sys.exit(rc)
