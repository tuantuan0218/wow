import pinggy, time
t = pinggy.start_tunnel(forwardto="localhost:22", type="tcp", autoreconnect=True)
last = None
while True:
    try:
        u = t.urls
    except Exception:
        time.sleep(5); continue
    if u and u != last:
        for x in u:
            print("URLS_CHANGE " + x, flush=True)
        last = u
    time.sleep(5)
