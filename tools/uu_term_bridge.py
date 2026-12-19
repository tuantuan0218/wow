#!/usr/bin/env python3
"""uu_term_bridge.py — 经 pywinpty 给 uuyc-cli term attach 一个交互终端，
把 UU远程 的远程终端会话桥接成 stdin/stdout 管道。
用法: python uu_term_bridge.py <device_id> [session_name]
后续命令通过 stdin 写入，输出实时从 stdout 读。
"""
import sys, time
from winpty import PtyProcess

DEV = sys.argv[1] if len(sys.argv) > 1 else ""
SESS = sys.argv[2] if len(sys.argv) > 2 else ""
CLI = r"C:\Program Files\Netease\GameViewer\bin\uuyc-cli.exe"

argv = [CLI, "term", "-d", DEV]
if SESS:
    argv += ["attach", SESS]
p = PtyProcess.spawn(argv, dimensions=(40, 120))

def read_all(timeout=3.0):
    buf = ""
    end = time.time() + timeout
    while time.time() < end:
        try:
            buf += p.read(4096)
        except Exception:
            break
        time.sleep(0.2)
    return buf

print(read_all(8), end="", flush=True)
for line in sys.stdin:
    p.write(line + "\r\n")
    print(read_all(4), end="", flush=True)
