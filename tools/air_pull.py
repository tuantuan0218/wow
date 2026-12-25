#!/usr/bin/env python3
# air_pull.py — sftp pull from 艾尔: python air_pull.py /remote/path C:\local\path
import sys
sys.path.insert(0, r'D:\tdsh\pymods')
import paramiko

cli = paramiko.SSHClient()
cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
cli.connect('192.168.1.12', port=22, username='zhaozicheng',
            key_filename=r'C:\Users\Administrator\.ssh\id_ed25519',
            look_for_keys=False, allow_agent=False, timeout=45)
sftp = cli.open_sftp()
sftp.get(sys.argv[1], sys.argv[2])
print('pulled', sys.argv[1], '->', sys.argv[2])
sftp.close()
cli.close()
