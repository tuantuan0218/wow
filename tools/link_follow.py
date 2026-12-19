#!/usr/bin/env python3
"""link_follow.py — 消费方 ssh config 自动跟随 ntfy ALIVE 播报（链路收口项 b / 缺口#3）。

流程：拉 ntfy 最新 MAC ALIVE → 解析最新端点 → 更新 ~/.ssh/config 受管块
（Host airpub，# BEGIN/END MANAGED）→ Git ssh echo 验证。
成功=静默（且只在本轮端点变化时才改 config）；失败=追加 .longtask/link_alerts.log
（告警不自行发 ntfy，交由巡检/人处理）。

用法：
  python tools/link_follow.py            # 真跑（dry_run=False）
  python tools/link_follow.py --dry-run  # 只打印将做的变更，不动 config、不告警
  python tools/link_follow.py --rollback # 回滚：恢复改块前自动备份 config.bak-linkfollow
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
CONFIG = HOME / ".ssh" / "config"
BACKUP = HOME / ".ssh" / "config.bak-linkfollow"
ALERT_LOG = Path(r"D:\tdsh\wow\.longtask\link_alerts.log")
GIT_SSH = r"D:\Git\usr\bin\ssh.exe"
KEY = str(HOME / ".ssh" / "id_ed25519")
SSH_USER = "zhaozicheng"
SSH_PORT = 22
BEGIN = "# BEGIN MANAGED link_follow (airpub) — auto-updated, do not edit"
END = "# END MANAGED link_follow (airpub)"

MAC_ALIVE_RE = re.compile(r"\bALIVE\b.*?ssh=([A-Za-z0-9.-]+\.run\.pinggy-free\.link):(\d+)")


def fetch_latest_endpoint():
    url = f"https://ntfy.sh/{TOPIC}/json?poll=1&since=3h"
    with urllib.request.urlopen(url, timeout=15) as r:
        rows = [json.loads(l) for l in r.read().splitlines() if l.strip()]
    latest = None  # (time, host, port, msg)
    for row in rows:
        if row.get("event") != "message":
            continue
        m = MAC_ALIVE_RE.search(row.get("message", ""))
        if m and "WIN_TUN" not in row["message"]:
            latest = (row["time"], m.group(1), int(m.group(2)), row["message"])
    if not latest:
        raise RuntimeError("ntfy 3h 内无 MAC ALIVE 播报")
    return latest


def read_managed_block():
    if not CONFIG.exists():
        return None
    text = CONFIG.read_text(encoding="utf-8", errors="replace")
    m = re.search(re.escape(BEGIN) + r"\n(.*?)" + re.escape(END) + r"\n?", text, re.S)
    return (text, m) if m else (text, None)


def build_block(host, port):
    return (
        f"{BEGIN}\n"
        "Host airpub\n"
        f"    HostName {host}\n"
        f"    Port {port}\n"
        f"    User {SSH_USER}\n"
        f"    IdentityFile {KEY}\n"
        "    BatchMode yes\n"
        "    StrictHostKeyChecking accept-new\n"
        "    ServerAliveInterval 30\n"
        "    ServerAliveCountMax 4\n"
        f"{END}\n"
    )


def alert(msg):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} [link_follow] {msg}"
    print(line)
    ALERT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with ALERT_LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def ssh_echo(host, port, timeout=25):
    cmd = [
        GIT_SSH, "-T", "-o", "BatchMode=yes", f"-o", f"ConnectTimeout={timeout}",
        "-o", "StrictHostKeyChecking=accept-new", "-i", KEY,
        "-p", str(port), f"{SSH_USER}@{host}", "echo LINK_FOLLOW_ECHO_OK",
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 15,
                       stdin=subprocess.DEVNULL)
    return p.returncode == 0 and "LINK_FOLLOW_ECHO_OK" in (p.stdout + p.stderr), (
        p.stdout + p.stderr).strip()[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--rollback", action="store_true")
    args = ap.parse_args()

    if args.rollback:
        if BACKUP.exists():
            shutil.copy2(BACKUP, CONFIG)
            print(f"rollback ok: {BACKUP} -> {CONFIG}")
            return 0
        print("no backup, nothing to roll back")
        return 1

    t, host, port, msg = fetch_latest_endpoint()
    age_min = (dt.datetime.now().timestamp() + 8 * 3600) - t  # ntfy time 为 epoch 秒
    age_min = max(0, (dt.datetime.now() - dt.datetime.fromtimestamp(t)).total_seconds() / 60)
    print(f"ntfy 最新 MAC ALIVE: {host}:{port}  age={age_min:.0f}min  msg={msg!r}")

    text, m = read_managed_block()
    current = None
    if m:
        hm = re.search(r"HostName (\S+)\s*\n\s*Port (\d+)", m.group(1))
        current = (hm.group(1), int(hm.group(2))) if hm else None
    print(f"config 现值: {current}")

    if current == (host, port):
        print("端点未变化，config 已是最新（仍做 echo 验证）")
    else:
        block = build_block(host, port)
        if args.dry_run:
            print("--- DRY-RUN 将写入的受管块 ---")
            print(block, end="")
            print("--- DRY-RUN 结束（config 未动）---")
        else:
            if not CONFIG.exists():
                new_text = block
            elif m:
                new_text = text[:m.start()] + block + text[m.end():]
                if not new_text.endswith("\n"):
                    new_text += "\n"
            else:
                new_text = (text.rstrip("\n") + "\n\n" + block) if text.strip() else block
            shutil.copy2(CONFIG, BACKUP) if CONFIG.exists() else None
            CONFIG.parent.mkdir(parents=True, exist_ok=True)
            CONFIG.write_text(new_text, encoding="utf-8")
            print(f"config 已更新 airpub -> {host}:{port}（备份 {BACKUP.name}）")

    ok, detail = ssh_echo(host, port)
    if ok:
        print(f"echo 验证通过（成功=静默，本行仅为 dry-run/手动运行输出）: {detail}")
        return 0
    if args.dry_run:
        print(f"[dry-run] echo 验证失败（不写告警）: {detail}")
        return 2
    alert(f"airpub={host}:{port} echo 验证失败: {detail}")
    return 3


if __name__ == "__main__":
    sys.exit(main())
