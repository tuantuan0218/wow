#!/usr/bin/env python3
"""link_follow_mac.py — mac 侧同逻辑消费方跟随（mac→win 方向，暂不启用；与 tools/link_follow.py 对偶）。

拉 ntfy 最新 WIN_TUN_ALIVE → 解析端点 → 更新 mac ~/.ssh/config 受管块
（Host winpub，# BEGIN/END MANAGED）→ ssh echo 验证（key=mac ~/.ssh/id_ed25519_zcode-local）。
成功静默；失败追加告警文件 ~/Library/Application Support/wowtunnel/link_alerts.log。
用法：python3 link_follow_mac.py [--dry-run] [--rollback]
"""
import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

TOPIC = "wowmac-t2s-9k3f"
HOME = Path.home()
DIR = HOME / "Library" / "Application Support" / "wowtunnel"
CONFIG = HOME / ".ssh" / "config"
BACKUP = HOME / ".ssh" / "config.bak-linkfollow"
ALERT_LOG = DIR / "link_alerts.log"
SSH_KEY = str(HOME / ".ssh" / "id_ed25519_zcode-local")
SSH_USER = "administrator"
BEGIN = "# BEGIN MANAGED link_follow (winpub) — auto-updated, do not edit"
END = "# END MANAGED link_follow (winpub)"
WIN_ALIVE_RE = re.compile(r"WIN_TUN_ALIVE\s+ssh=([A-Za-z0-9.-]+\.run\.pinggy-free\.link):(\d+)")


def fetch_latest():
    # mac 自带 python3.9 urllib 对 ntfy TLS 握手失败（SSLEOFError），统一走 curl（与 keeper 播报同姿势）
    p = subprocess.run(["/usr/bin/curl", "-s", "-m", "20",
                        f"https://ntfy.sh/{TOPIC}/json?poll=1&since=3h"],
                       capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        raise RuntimeError(f"curl ntfy 失败 rc={p.returncode}: {p.stderr[:200]}")
    rows = [json.loads(l) for l in p.stdout.splitlines() if l.strip()]
    latest = None
    for row in rows:
        if row.get("event") != "message":
            continue
        m = WIN_ALIVE_RE.search(row.get("message", ""))
        if m:
            latest = (row["time"], m.group(1), int(m.group(2)), row["message"])
    if not latest:
        raise RuntimeError("ntfy 3h 内无 WIN_TUN_ALIVE 播报")
    return latest


def read_block():
    if not CONFIG.exists():
        return None
    text = CONFIG.read_text(encoding="utf-8", errors="replace")
    m = re.search(re.escape(BEGIN) + r"\n(.*?)" + re.escape(END) + r"\n?", text, re.S)
    return text, m


def build_block(host, port):
    return (f"{BEGIN}\nHost winpub\n    HostName {host}\n    Port {port}\n"
            f"    User {SSH_USER}\n    IdentityFile {SSH_KEY}\n    BatchMode yes\n"
            "    StrictHostKeyChecking accept-new\n    ServerAliveInterval 30\n"
            f"    ServerAliveCountMax 4\n{END}\n")


def alert(msg):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} [link_follow_mac] {msg}"
    print(line)
    ALERT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with ALERT_LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def ssh_echo(host, port):
    cmd = ["/usr/bin/ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
           "-o", "StrictHostKeyChecking=accept-new", "-i", SSH_KEY,
           "-p", str(port), f"{SSH_USER}@{host}", "echo LINK_FOLLOW_MAC_ECHO_OK"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=40,
                       stdin=subprocess.DEVNULL)
    return p.returncode == 0 and "LINK_FOLLOW_MAC_ECHO_OK" in (p.stdout + p.stderr), (p.stdout + p.stderr).strip()[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--rollback", action="store_true")
    args = ap.parse_args()
    if args.rollback:
        if BACKUP.exists():
            shutil.copy2(BACKUP, CONFIG)
            print("rollback ok")
            return 0
        print("no backup")
        return 1
    t, host, port, msg = fetch_latest()
    age = (dt.datetime.now() - dt.datetime.fromtimestamp(t)).total_seconds() / 60
    print(f"ntfy 最新 WIN_TUN_ALIVE: {host}:{port} age={age:.0f}min {msg!r}")
    text, m = read_block()
    cur = None
    if m:
        hm = re.search(r"HostName (\S+)\s*\n\s*Port (\d+)", m.group(1))
        cur = (hm.group(1), int(hm.group(2))) if hm else None
    if args.dry_run:
        print("--- DRY-RUN block ---\n" + build_block(host, port) + "--- end ---")
    elif cur != (host, port):
        block = build_block(host, port)
        if m:
            new_text = text[:m.start()] + block + text[m.end():]
        else:
            new_text = (text.rstrip("\n") + "\n\n" + block) if text.strip() else block
        if CONFIG.exists():
            shutil.copy2(CONFIG, BACKUP)
        CONFIG.write_text(new_text, encoding="utf-8")
        print(f"config 已更新 winpub -> {host}:{port}")
    ok, detail = ssh_echo(host, port)
    if ok:
        print("echo ok")
        return 0
    if not args.dry_run:
        alert(f"winpub={host}:{port} echo 验证失败: {detail}")
    else:
        print(f"[dry-run] echo fail: {detail}")
    return 3


if __name__ == "__main__":
    sys.exit(main())
