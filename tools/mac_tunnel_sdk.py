#!/usr/bin/env python3
# pinggy SDK TCP 隧道：URL 变化时打印 URLS_CHANGE 行（供外层 keeper 播报 ntfy）
import pinggy, time

t = pinggy.start_tunnel(forwardto="localhost:22", type="tcp", autoreconnect=True)
last = None
while True:
    try:
        u = t.urls
    except Exception as e:
        print(f"SDK_ERR {time.strftime('%m-%d %H:%M:%S')} {e}", flush=True)
        time.sleep(5)
        continue
    if u and u != last:
        for x in u:
            print(f"URLS_CHANGE {time.strftime('%m-%d %H:%M:%S')} {x}", flush=True)
        last = u
    time.sleep(5)