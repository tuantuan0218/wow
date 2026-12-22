#!/usr/bin/env python3
# mac_wake_watch — 等 5900 端口活 → 立即 vncdotool 抓屏
import socket, time, sys, subprocess
while True:
    try:
        s=socket.create_connection(('192.168.1.12',5900),timeout=3); s.close()
        print(time.strftime('%H:%M:%S'),'5900 活了, 接管!', flush=True)
        subprocess.run([sys.executable, r'D:\tdsh\wow\tools\mac_autoclick.py'], timeout=900)
        print('接管结束', flush=True); break
    except Exception as e:
        pass
    time.sleep(10)
