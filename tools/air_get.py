#!/usr/bin/env python3
# air_get.py — paramiko SFTP 从艾尔拉文件
import sys, os
sys.path.insert(0, r'D:\tdsh\pymods')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paramiko
from air_ssh import connect

def get(remote, local):
    cli = connect()
    try:
        sftp = cli.open_sftp()
        sftp.get(remote, local)
        print('GOT', remote, '->', local, os.path.getsize(local), 'bytes')
    finally:
        cli.close()

if __name__ == '__main__':
    get(sys.argv[1], sys.argv[2])
