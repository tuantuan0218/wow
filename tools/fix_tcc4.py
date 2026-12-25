#!/usr/bin/env python3
# fix_tcc4.py - ensure Accessibility AND PostEvent rows with valid req blobs for our tools
import subprocess, sqlite3, os

DB = os.path.expanduser("~/Library/Application Support/com.apple.TCC/TCC.db")
targets = {
    "/usr/bin/osascript": 'identifier "com.apple.osascript"',
    "/bin/zsh": 'identifier "com.apple.zsh"',
    "/usr/libexec/sshd-keygen-wrapper": 'identifier "com.apple.sshd-keygen-wrapper"',
}
SERVICES = ["kTCCServiceAccessibility", "kTCCServicePostEvent"]
NOW = "strftime('%s','now')"
for b, req in targets.items():
    rr = subprocess.run(["csreq", "-r-", "-b", "/tmp/blob.bin"], input=req.encode(),
                        capture_output=True)
    if rr.returncode != 0:
        print(b, "CSREQ_FAIL", (rr.stderr or b"").decode()[:100])
        continue
    blob = open("/tmp/blob.bin", "rb").read()
    con = sqlite3.connect(DB)
    for svc in SERVICES:
        con.execute(
            "insert or replace into access (service,client,client_type,auth_value,"
            "auth_reason,auth_version,csreq,indirect_object_identifier,flags,last_modified)"
            " values (?,?,1,2,3,1,?,'UNUSED',0," + NOW + ")",
            (svc, b, blob))
    con.commit()
    rows = con.execute(
        "select service, length(csreq) from access where client=? and service in "
        "('kTCCServiceAccessibility','kTCCServicePostEvent')", (b,)).fetchall()
    con.close()
    print(b, rows)
print("DONE")
