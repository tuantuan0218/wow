#!/usr/bin/env python3
# mcp_cua2.py - wait for ready, then MCP initialize + tools/list, log everything
import subprocess, json, time, os, threading, select

B = "/Applications/ZCode.app/Contents/Resources/cua-helper/ZCode Computer Use.app/Contents/MacOS/ZCode Computer Use"
LOG = "/tmp/mcp2.log"
lf = open(LOG, "w")

def log(*a):
    print(*a, file=lf, flush=True)

p = subprocess.Popen([B], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
ready = threading.Event()

def rd_err():
    for line in iter(p.stderr.readline, b""):
        t = line.decode("utf-8", "replace").rstrip()
        log("STDERR:", t[:1500])
        if '"ready":true' in t:
            ready.set()

threading.Thread(target=rd_err, daemon=True).start()

def send(obj):
    s = json.dumps(obj)
    log("SEND:", s[:800])
    p.stdin.write((s + "\n").encode())
    p.stdin.flush()

ok = ready.wait(25)
log("READY:", ok)

send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "pi", "version": "1"}}})

def read_for(secs):
    end = time.time() + secs
    buf = b""
    while time.time() < end:
        r, _, _ = select.select([p.stdout], [], [], 0.5)
        if not r:
            if p.poll() is not None:
                log("PROC EXITED rc=", p.returncode)
                break
            continue
        chunk = os.read(p.stdout.fileno(), 65536)
        if not chunk:
            log("STDOUT EOF")
            break
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            log("OUT:", line.decode("utf-8", "replace")[:6000])
    if buf:
        log("OUT(PARTIAL):", buf.decode("utf-8", "replace")[:1000])

read_for(35)
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
read_for(35)

try:
    p.kill()
except Exception:
    pass
log("DONE")
