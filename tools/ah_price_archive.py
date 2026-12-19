# -*- coding: utf-8 -*-
"""ah_price_archive.py — 从 GUGU.lua 的 AuctionArbitrageDB.scans 构建拍卖行价格史。

源结构（2026-12-19 实勘，74.6MB）：
    AuctionArbitrageDB = { ..., ["scans"] = { { ...scan 元素... }, ... } }
    scan 元素为扁平表，关键字段：
      ["timestamp"]  = unix 秒（解析完成时刻；与 parseCompletedAt 相同）
      ["receivedAt"] = unix 秒（收到原始数据时刻）
      ["market"]     = "CN5 Realm 1 PvP|Alliance|cn" / "|Alliance|cn" / "|Neutral|cn"（含中立市场）
      ["listingCount"] / ["full"] / ["addonVersion"] / ["build"] 等
      ["data"]       = 单行巨串，挂单以 ';' 分隔，每条 "itemID:stack:unit:0:1"
                       （unit = 单件买价，铜；stack = 堆叠数量）

输出：tools/ah_price_history.jsonl，每行
    {"ts": int, "market": str, "items": {itemID: {"n","low","p25","med","p75","max"}}}
幂等：jsonl 中已存在的 (ts, market) 跳过（ts 相同但市场不同仍写入，防中立市场被吞）。

解析方式：行级流式状态机（不整文件入 Lua 解析器），内存 ~O(单 scan 聚合)。
用法：
    python tools/ah_price_archive.py            # 读最新 scan 并追加 jsonl
    python tools/ah_price_archive.py --all      # 全部 scan 逐个追加（幂等）
    python tools/ah_price_archive.py --json -   # 打印本次聚合结果
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
GUGU_SV = Path(r"D:/World of Warcraft/_forever_/WTF/Account/155878451#2/SavedVariables/GUGU.lua")
OUT = HERE / "ah_price_history.jsonl"

SCAN_KEYS = {"timestamp", "receivedAt", "market", "data", "listingCount", "full"}


def iter_scan_blocks(path: Path):
    """流式产出 scans[] 里的每个 scan 元素（dict，仅保留 SCAN_KEYS）。
    状态机：进入 ["scans"] = { 后，行 '{' 开元素、'}' 关元素，'}' 单独成行且不在元素内 = scans 收口。
    """
    in_scans = False
    in_elem = False
    depth = 0  # 元素内嵌套深度（防万一出现嵌套表；正常为 0）
    cur: dict[str, str] = {}

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not in_scans:
                if s.startswith('["scans"]'):
                    in_scans = True
                continue
            if not in_elem:
                if s == "{":
                    in_elem = True
                    depth = 0
                    cur = {}
                elif s.startswith("}"):        # scans 收口
                    break
                continue
            # 元素内
            if depth == 0:
                if s == "},":                  # 元素结束（数组元素带逗号）
                    yield cur
                    in_elem = False
                    cur = {}
                    continue
                if s.startswith("}"):          # 最后一个元素（无逗号）
                    yield cur
                    break
                # 键行：["k"] = value,
                m = s.split("] = ", 1)
                if m and m[0].startswith('["'):
                    key = m[0][2:].rstrip('"')
                    val = m[1].rstrip(",").rstrip() if len(m) > 1 else ""
                    if key in SCAN_KEYS:
                        cur[key] = val
            elif s.startswith("}"):
                depth -= 1
            elif s.endswith("{"):
                depth += 1


def parse_data(data: str) -> dict[int, list[int]]:
    """'iid:stack:unit:0:1;...' → {itemID: [unit,...]}，unit<=0 丢弃。"""
    out: dict[int, list[int]] = {}
    for lot in data.split(";"):
        f = lot.split(":")
        if len(f) < 3:
            continue
        try:
            iid = int(f[0])
            unit = int(f[2])
        except ValueError:
            continue
        if unit > 0:
            out.setdefault(iid, []).append(unit)
    return out


def aggregate(scan: dict) -> dict | None:
    """单 scan → jsonl 行 dict；缺关键字段返回 None。"""
    ts_raw = scan.get("timestamp") or scan.get("receivedAt") or ""
    try:
        ts = int(ts_raw)
    except ValueError:
        return None
    market = (scan.get("market") or "").strip('"')
    data = scan.get("data", "").strip('"')
    if not data:
        return None
    units = parse_data(data)
    items = {}
    for iid, us in units.items():
        us.sort()
        n = len(us)
        items[str(iid)] = {
            "n": n,
            "low": us[0],
            "p25": us[max(0, int(round(0.25 * (n - 1))))],
            "med": us[n // 2] if n % 2 else (us[n // 2 - 1] + us[n // 2]) // 2,
            "p75": us[min(n - 1, int(round(0.75 * (n - 1))))],
            "max": us[-1],
        }
    return {"ts": ts, "market": market, "items": items}


def existing_keys(path: Path) -> set[str]:
    """已归档的 'ts|market' 集合（幂等去重）。"""
    keys: set[str] = set()
    if not path.exists():
        return keys
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                keys.add(f"{rec.get('ts')}|{rec.get('market')}")
            except json.JSONDecodeError:
                continue
    return keys


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=GUGU_SV)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--all", action="store_true", help="归档全部 scan（默认只取最新一个）")
    ap.add_argument("--once", action="store_true", help="同默认：只取最新一个（显式别名）")
    ap.add_argument("--json", action="store_true", help="打印本次写入的行")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    t0 = time.time()
    done = existing_keys(args.out)
    scans = list(iter_scan_blocks(args.src))
    print(f"解析完成：{len(scans)} 个 scan，耗时 {time.time()-t0:.1f}s")
    if args.json:
        # 摘要：scan 数 / 覆盖 itemID 数 / 最新 ts / 市场清单
        union: set[str] = set()
        for sc in scans:
            data = sc.get("data", "").strip('"')
            for lot in data.split(";"):
                f = lot.split(":")
                if len(f) >= 3 and f[0].isdigit() and int(f[2]) > 0:
                    union.add(f[0])
        tss = [int((s.get("timestamp") or s.get("receivedAt") or 0))
               for s in scans if (s.get("timestamp") or s.get("receivedAt", "")).isdigit()]
        mkts = [s.get("market", "").strip('"') for s in scans]
        print(json.dumps({
            "scans": len(scans),
            "items_covered": len(union),
            "latest_ts": max(tss) if tss else None,
            "latest_market": mkts[tss.index(max(tss))] if tss else None,
            "markets": sorted(set(mkts)),
        }, ensure_ascii=False))

    targets = scans if args.all else scans[-1:]
    written = 0
    for scan in targets:
        rec = aggregate(scan)
        if rec is None:
            print("跳过：scan 缺 timestamp/data")
            continue
        key = f"{rec['ts']}|{rec['market']}"
        if key in done:
            print(f"跳过（已归档）：ts={rec['ts']} market={rec['market']}")
            continue
        with args.out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
        done.add(key)
        written += 1
        n_items = len(rec["items"])
        print(f"已归档：ts={rec['ts']} market={rec['market'] or '(空)'} items={n_items}")
        if args.json:
            print(json.dumps({**rec, "items": dict(list(rec["items"].items())[:5])},
                             ensure_ascii=False)[:1200])
    print(f"共写入 {written} 行 → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
