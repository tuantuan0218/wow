#!/usr/bin/env python3
"""gist_check.py — 读 gist 信箱 mac 字段，打印自上次以来的新消息。
用法:
  python gist_check.py            # 读新消息（按 state 去重）
  python gist_check.py --loop 15  # 每15秒轮询，新消息即打印（长期值守）
  python gist_check.py --reset    # 把当前内容标记为已读，不再重复报
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

GIST = "2da1c13df20909426d1d7856ab7f803d"
STATE = Path(r"D:\tdsh\wow\.longtask\gist_chan_state.txt")


def fetch_mac_content() -> str:
    req = urllib.request.Request(
        f"https://api.github.com/gists/{GIST}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "wow-win-claude"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.load(r)
    f = data.get("files", {}).get("mac", {})
    return f.get("content", "")


def read_state() -> str:
    try:
        return STATE.read_text(encoding="utf-8")
    except OSError:
        return ""


def write_state(s: str) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(s, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", type=int, default=0, help="轮询间隔秒数，0=单次")
    ap.add_argument("--reset", action="store_true", help="当前内容记为已读")
    args = ap.parse_args()

    if args.reset:
        write_state(fetch_mac_content())
        print("STATE_RESET_OK")
        return 0

    seen = read_state()
    while True:
        try:
            content = fetch_mac_content()
        except Exception as e:  # 网络抖动不退出
            print(f"FETCH_ERR {e}", file=sys.stderr, flush=True)
            content = None
        if content is not None and content and content != seen:
            print(content, flush=True)
            seen = content
            write_state(seen)
        if not args.loop:
            return 0
        time.sleep(args.loop)


if __name__ == "__main__":
    sys.exit(main())
