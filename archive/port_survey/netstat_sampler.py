"""采样 netstat TCP 连接（排除时间戳噪音），输出 TSV。"""
import subprocess, time, sys, os
out = open(r"D:\tdsh\wow\port_survey\netstat_samples.tsv", "a", encoding="utf-8")
end = time.time() + 3600
while time.time() < end:
    r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
    ts = time.strftime("%H:%M:%S")
    for line in r.stdout.splitlines():
        ls = line.split()
        if len(ls) >= 5 and ls[0] == "TCP" and ls[3] == "ESTABLISHED":
            out.write(f"{ts}\t{ls[1]}\t{ls[2]}\t{ls[4]}\n")
    out.flush()
    time.sleep(3)
