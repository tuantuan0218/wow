# -*- coding: utf-8 -*-
"""air_watch_loop — Air 唤醒守望常驻版（24h 窗）+ pachat 回音盯梢。

蓝本: .longtask/tmp/air_watch.sh (45min 版) — Python 重写以便常驻。
设计 (2026-12-19, plan: air-wake-watch):
  - 每 20s 一拍: ICMP ping 192.168.1.13 (-n 2 -w 1000)；
    每 5 拍附带一次 mDNS 解析 zhaozichengdeMacBook-Air.local。
  - 离→在线沿触发: ntfy 播报 AIR_UP (标题) + 正文含时间戳与 22 端口探测结果;
    在线期每 3 拍 (~60s) 复探并记日志, 不重复播报 (状态沿)。
  - pachat DM 盯梢: 每 10min read 会话 XMp4GlTOHftoTljJ --limit 5
    (PACHAT_TOKEN 读自 D:/tdsh/wow/.pachat/wow-line.token);
    出现 #序号 > 基线 → ntfy 播报 AIR_DM_REPLY, 读到内容记日志留档。
  - 24h 硬时限: monotonic > 86400 自退出 + ntfy 播报 AIR_WATCH_EXPIRED。
  - 单拍异常 catch 后记日志继续; ntfy 失败重试 1 次后放弃该拍。
铁律遵守: 不写 C 盘(日志/状态全落 D)、不做计划任务/启动项/服务。
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

AIR_IPS = ("192.168.1.12", "192.168.1.13")
MDNS_HOST = "zhaozichengdeMacBook-Air.local"
NTFY_URL = "https://ntfy.sh/wowmac-t2s-9k3f"
LOG = r"D:\tdsh\wow\.longtask\tmp\air_watch_persistent.log"
TOKEN_FILE = r"D:\tdsh\wow\.pachat\wow-line.token"
PACHAT_MJS = r"C:\Users\Administrator\.pachat\pachat.mjs"
DM_SESSION = "XMp4GlTOHftoTljJ"

BEAT_SEC = 20
MDNS_EVERY = 5          # 每 5 拍附带一次 mDNS
RECHECK_EVERY = 3       # 在线期每 3 拍复探 (~60s)
DM_EVERY_SEC = 600      # pachat DM read 周期
MAX_LIFE_SEC = 86400    # 24h 硬时限

_seq_re = re.compile(r"#(\d+)")


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")
    except OSError:
        pass


def ntfy(title: str, message: str) -> bool:
    """ntfy JSON 播报, 失败重试 1 次后放弃该拍。"""
    body = json.dumps({"topic": os.path.basename(NTFY_URL),
                       "title": title, "message": message}).encode("utf-8")
    for attempt in (1, 2):
        try:
            req = urllib.request.Request(
                NTFY_URL, data=body,
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=10) as r:
                if getattr(r, "status", 0) < 300:
                    return True
        except Exception as e:
            log(f"NTFY_FAIL attempt={attempt} title={title} err={e!r}")
            time.sleep(2)
    return False


AIR_HIT = None  # 最近一次命中的 IP


def ping_air() -> bool:
    """ICMP ping 2 包, 每包超时 1s。

    铁律: ping 输出是系统码页(GBK), -X utf8 下 text=True 会用 UTF-8 解码
    炸 reader thread → 只取 returncode, 不解码输出。
    判据铁律 (21:3x 实锤): Windows ping 把自身「无法访问目标主机」也计入
    已接收 → rc=0 假上线 (AIR_UP×2 误报根因)。真回显才有 TTL=, unreachable 没有。
    """
    global AIR_HIT
    for ip in AIR_IPS:
        try:
            p = subprocess.run(
                ["ping", "-n", "2", "-w", "1000", ip],
                capture_output=True, timeout=8,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if p.returncode == 0 and b"TTL=" in p.stdout:
                AIR_HIT = ip
                return True
        except Exception as e:
            log(f"PING_ERR {e!r}")
    return False


def tcp22() -> bool:
    """TCP 22 探测, 1.5s 超时。"""
    try:
        with socket.create_connection((AIR_HIT or AIR_IPS[0], 22), timeout=1.5):
            return True
    except OSError:
        return False


def mdns() -> bool:
    """mDNS 解析, 失败静默。"""
    try:
        socket.setdefaulttimeout(3)
        socket.gethostbyname(MDNS_HOST)
        return True
    except OSError:
        return False


def dm_read() -> tuple[int, str]:
    """pachat DM read; 返回 (最大 #序号, 原始输出摘录)。异常返回 (-1, err)。"""
    try:
        env = dict(os.environ)
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            env["PACHAT_TOKEN"] = f.read().strip()
        p = subprocess.run(
            ["node", PACHAT_MJS, "read", DM_SESSION, "--limit", "5"],
            capture_output=True, timeout=60, env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out = ((p.stdout or b"") + (p.stderr or b"")).decode(
            "utf-8", errors="replace")
        seqs = [int(m) for m in _seq_re.findall(out)]
        return (max(seqs) if seqs else 0), out
    except Exception as e:
        return -1, repr(e)


def main() -> int:
    log("=== air_watch_loop START pid=%d beat=%ds window=24h ==="
        % (os.getpid(), BEAT_SEC))
    start = time.monotonic()
    online = False            # 状态沿: 离→在线才播 AIR_UP
    dm_last_seq = -1          # DM 基线; 首拍 read 后设为实值
    dm_checked_at = -1e9      # 首拍立即跑一次 DM read
    beat = 0

    while True:
        now = time.monotonic()
        if now - start > MAX_LIFE_SEC:
            log("WATCH_EXPIRED 24h window over")
            ntfy("AIR_WATCH_EXPIRED",
                 f"air_watch_loop 24h 窗口到期自退出 (pid {os.getpid()})。"
                 f"Air 全程未上线; owner 三选一 (A 开盖/B Authorize/C 验证码) 仍待。")
            return 0

        beat += 1
        ts = time.strftime("%H:%M:%S")
        try:
            ok = ping_air()
            if ok and (not online or beat % RECHECK_EVERY == 0):
                p22 = tcp22()
                m = (beat % MDNS_EVERY == 0) and mdns()
                tag = f"PING_OK TCP22_{'OPEN' if p22 else 'CLOSED'}"
                if m:
                    tag += " MDNS_OK"
                log(tag)
                if not online:
                    online = True
                    msg = (f"Air 上线 @{ts} (ip {AIR_HIT})\n"
                           f"TCP22: {'OPEN' if p22 else 'CLOSED'}"
                           f"{' | mDNS OK' if m else ''}\n"
                           f"22 开→按 air_link_sop.md §6 直连平移; "
                           f"22 关→经 pachat DM 让 Zjsx3 ZCode 开 Remote Login。")
                    ntfy("AIR_UP", msg)
                    log(f"AIR_UP notified TCP22_{'OPEN' if p22 else 'CLOSED'}")
            elif ok:
                log(f"PING_OK (recheck) @{ts}")
            elif online:
                online = False
                log(f"AIR_DOWN edge @{ts} (离→睡, 沿复位)")
            else:
                log(f"PING_FAIL @{ts}")

            # mDNS 兜底: ping 不通但 mDNS 可能命中 (同网段 ICMP 被防火墙滤时)
            if not ok and beat % MDNS_EVERY == 0 and mdns():
                p22 = tcp22()
                log(f"MDNS_ONLY_OK TCP22_{'OPEN' if p22 else 'CLOSED'}")
                if not online:
                    online = True
                    ntfy("AIR_UP", f"Air 上线(mDNS) @{ts} host={MDNS_HOST}\n"
                          f"TCP22: {'OPEN' if p22 else 'CLOSED'}")
        except Exception as e:
            log(f"BEAT_ERR {e!r}")

        # pachat DM 盯梢 (首拍立即, 此后每 10min)
        try:
            if time.monotonic() - dm_checked_at >= DM_EVERY_SEC:
                dm_checked_at = time.monotonic()
                seq, out = dm_read()
                if seq < 0:
                    log(f"DM_READ_ERR {out}")
                elif dm_last_seq < 0:
                    dm_last_seq = seq
                    log(f"DM_SEQ_BASELINE={seq}")
                elif seq > dm_last_seq:
                    log(f"DM_REPLY seq {dm_last_seq}->{seq}")
                    keep = out[:1200]
                    log(f"DM_CONTENT_BEGIN\n{keep}\nDM_CONTENT_END")
                    ntfy("AIR_DM_REPLY",
                         f"pachat DM {DM_SESSION} 有回音: 新 seq 至 #{seq}。\n"
                         f"摘要已记 air_watch_persistent.log, 请值守会话跟进。")
                    dm_last_seq = seq
                else:
                    log(f"DM_SEQ={seq} (无新)")
        except Exception as e:
            log(f"DM_BEAT_ERR {e!r}")

        time.sleep(BEAT_SEC)


if __name__ == "__main__":
    sys.exit(main())
