#!/usr/bin/env python3
# fix_tcc2.py - give the NULL-csreq Accessibility rows real code-requirement blobs
import subprocess, sqlite3, os, sys

DB = os.path.expanduser("~/Library/Application Support/com.apple.TCC/TCC.db")
targets = ["/usr/bin/osascript", "/bin/zsh", "/usr/libexec/sshd-keygen-wrapper"]

for b in targets:
    r = subprocess.run(["codesign", "-d", "-r-", b], capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    req = None
    for line in out.splitlines():
        if "designated =>" in line:
            req = line.split("designated =>", 1)[1].strip()
    if not req:
        print(b, "NO_DR", r.returncode)
        continue
    rr = subprocess.run(["csreq", "-r", req, "-b", "/tmp/blob.bin"], capture_output=True, text=True)
    if rr.returncode != 0:
        print(b, "CSREQ_FAIL", rr.stderr.strip()[:100])
        continue
    blob = open("/tmp/blob.bin", "rb").read()
    con = sqlite3.connect(DB)
    cur = con.execute(
        "update access set csreq=? where client=? and service='kTCCServiceAccessibility'",
        (blob, b))
    con.commit()
    n = cur.rowcount
    con.close()
    print(b, "blob", len(blob), "rows_updated", n)

print("DONE")
