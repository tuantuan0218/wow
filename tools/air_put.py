#!/usr/bin/env python3
# air_put.py — paramiko SFTP 推文件到艾尔
# 用法: python air_put.py <本地文件> <远端路径>
import sys, os, time
sys.path.insert(0, r'D:\tdsh\pymods')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paramiko
from air_ssh import connect

def put(local, remote):
    cli = connect()
    try:
        sftp = cli.open_sftp()
        total = os.path.getsize(local)
        t0 = time.time()
        last = [0, t0]
        def cb(done, tot):
            now = time.time()
            if now - last[1] >= 10:
                rate = (done - last[0]) / max(now - last[1], 1e-9) / 1024
                print(f'  {done/1e6:.0f}/{tot/1e6:.0f}MB  {rate:.0f}KB/s', flush=True)
                last[0], last[1] = done, now
        sftp.put(local, remote, callback=cb)
        dt = time.time() - t0
        print(f'DONE {total} bytes in {dt:.0f}s ({total/max(dt,1e-9)/1024:.0f}KB/s avg)')
        st = sftp.stat(remote)
        print('REMOTE-SIZE', st.st_size, 'OK' if st.st_size == total else 'MISMATCH')
    finally:
        cli.close()

if __name__ == '__main__':
    put(sys.argv[1], sys.argv[2])
