"""每 5 分钟一轮探测真实端点端口状态，积累开服时刻表。"""
import socket, time

TARGETS = [
    ("118.31.18.157", 1119),
    ("47.96.139.53", 3724),
    ("116.62.141.255", 3724),
    ("47.111.91.172", 3724),
    ("121.41.170.161", 3724),
]
out = open(r"D:\tdsh\wow\port_survey\timetable.tsv", "a", encoding="utf-8")
deadline = time.time() + 6 * 3600
while time.time() < deadline:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    row = [ts]
    for host, port in TARGETS:
        s = socket.socket(); s.settimeout(3)
        try:
            s.connect((host, port)); row.append(f"{host}:{port}=OPEN")
        except OSError as e:
            row.append(f"{host}:{port}={type(e).__name__}")
        finally:
            s.close()
        time.sleep(0.05)
    out.write("\t".join(row) + "\n"); out.flush()
    # 等 5 分钟
    time.sleep(max(0, 300 - 15))
