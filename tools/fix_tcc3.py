#!/usr/bin/env python3
# fix_tcc3.py - simple identifier requirements (any req the binary satisfies works for TCC)
import subprocess, sqlite3, os

DB = os.path.expanduser("~/Library/Application Support/com.apple.TCC/TCC.db")
targets = {
    "/usr/bin/osascript": 'identifier "com.apple.osascript"',
    "/bin/zsh": 'identifier "com.apple.zsh"',
    "/usr/libexec/sshd-keygen-wrapper": 'identifier "com.apple.sshd-keygen-wrapper"',
}
for b, req in targets.items():
    rr = subprocess.run(["csreq", "-r-", "-b", "/tmp/blob.bin"], input=req.encode(), capture_output=True)
    if rr.returncode != 0:
        print(b, "CSREQ_FAIL", (rr.stderr or "").strip()[:120])
        continue
    blob = open("/tmp/blob.bin", "rb").read()
    con = sqlite3.connect(DB)
    cur = con.execute(
        "update access set csreq=? where client=? and service='kTCCServiceAccessibility'",
        (blob, b))
    con.commit()
    n = cur.rowcount
    con.close()
    print(b, "blob", len(blob), "rows", n)
print("DONE")
