#!/usr/bin/env python3
# mcp_cua.py — 用 MCP stdio 驱动 ZCode Computer Use (cua-helper)
# 用法: python3 mcp_cua.py [tool_name] [json_args]
import subprocess, json, sys, time, select, os

B = "/Applications/ZCode.app/Contents/Resources/cua-helper/ZCode Computer Use.app/Contents/MacOS/ZCode Computer Use"
OUT = "/tmp/mcp_out.txt"


def log(s):
    with open(OUT, "a") as f:
        f.write(s + "\n")


def main():
    open(OUT, "w").close()
    tool = sys.argv[1] if len(sys.argv) > 1 else ""
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    p = subprocess.Popen([B], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "pi", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    if tool:
        msgs.append({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                     "params": {"name": tool, "arguments": args}})
    for m in msgs:
        p.stdin.write((json.dumps(m) + "\n").encode())
    p.stdin.flush()
    want = 3 if tool else 2
    got = 0
    buf = b""
    deadline = time.time() + 45
    while time.time() < deadline and got < want:
        r, _, _ = select.select([p.stdout], [], [], 1.0)
        if not r:
            continue
        chunk = os.read(p.stdout.fileno(), 262144)
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            s = line.decode("utf-8", "replace").strip()
            if s:
                log(s[:6000])
                got += 1
    r, _, _ = select.select([p.stderr], [], [], 1.0)
    if r:
        log("STDERR: " + os.read(p.stderr.fileno(), 8192).decode("utf-8", "replace")[:1500])
    try:
        p.stdin.close()
    except Exception:
        pass
    time.sleep(0.5)
    try:
        p.kill()
    except Exception:
        pass


main()
