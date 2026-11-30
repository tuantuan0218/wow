# -*- coding: utf-8 -*-
"""ahd_rescreen.py — 用 GUGU 历史单价复筛 AHDriver 全簿自评候选。

为什么必须复筛：AHDriver 的 evaluate() 只用订单簿自身（最低价 vs 全簿中位），
全簿里混着「一铜挂单 + 天价挂单」，中位会被抬到离谱的位置——
2026-12-01 首份报告里 120 个候选的自评 ROI 普遍 60%~99%，全是幻象
（实证：itemID 4019 自评中位 53G，而 GUGU 11-29 会话中位只有 1.26G）。

正确做法：拿 GUGU 上一会话（old session）的历史中位当公平价，
要求 买价 ≤ 公平价 × ratio，并且挂单数 ≥ min_lots（流动性）与买价 ≤ 硬顶。

用法：
    python tools/ahd_rescreen.py                 # 默认 ratio 0.4 / min_lots 15 / 20G
    python tools/ahd_rescreen.py --ratio 0.5 --min-lots 10 --cap-g 50
    python tools/ahd_rescreen.py --json out.json
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

import ahd_reader  # noqa: E402

GUGU_SV = Path(r"D:/World of Warcraft/_forever_/WTF/Account/155878451#2/SavedVariables/GUGU.lua")


# ── GUGU 历史单价 ───────────────────────────────────────────────────────────
def load_gugu_history(path: Path = GUGU_SV):
    """返回 {itemID: {session_at: unit_copper}}，只取 |Alliance|cn 市场段。

    GUGU.lua 有多个 |Alliance|cn 段（trade / arbitrage / marketdesk），
    历史单价只在带 ["historical"] = true 的条目里，且各段不重复，
    因此直接全文扫描比按段切安全（段边界随版本漂移）。
    """
    text = path.read_text(encoding="utf-8", errors="replace")
    hist: dict[int, dict[int, int]] = {}
    pat = re.compile(
        r'\[(\d+)\] = \{\n\["at"\] = (\d+),\n\["source"\] = "scan",\n'
        r'\["historical"\] = true,\n\["state"\] = "priced",\n\["unit"\] = (\d+),')
    for m in pat.finditer(text):
        iid, at, unit = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if unit > 0:
            hist.setdefault(iid, {})[at] = unit
    return hist


def load_item_names(path: Path = GUGU_SV):
    """GUGU itemCatalog 解码：'s' + hex(UTF-8)，CJK 首字节高半字节 e 被吃掉时长度奇数，补回。"""
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r'\["itemCatalog"\] = "([^"]*)"', text)
    if not m:
        return {}
    names: dict[int, str] = {}
    for entry in m.group(1).split(";"):
        f = entry.split(",")
        if len(f) < 2 or f[1] in ("-", ""):
            continue
        h = f[1][2:] if f[1].startswith("se") else f[1][1:]
        if len(h) % 2:
            h = "e" + h
        try:
            nm = bytes.fromhex(h).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            continue
        if nm.strip():
            names[int(f[0])] = nm
    return names


def fair_price(history: dict[int, int], scan_at: int):
    """公平价 = 扫描之前那些会话的中位（排除当轮自身，避免自我印证）。"""
    old = [u for at, u in sorted(history.items()) if at < scan_at]
    if not old:
        return None, 0
    return statistics.median(old), len(old)


# ── 复筛 ────────────────────────────────────────────────────────────────────
def rescreen(deals, history, names, scan_at, ratio: float, min_lots: int, cap_copper: int):
    rows = []
    for d in deals:
        iid = d["itemID"]
        fair, n_old = fair_price(history.get(iid, {}), scan_at)
        if fair is None:
            continue
        lowest = d["lowest"]
        if lowest > fair * ratio or d["lots"] < min_lots or lowest > cap_copper:
            continue
        rows.append({
            "itemID": iid,
            "name": names.get(iid, ""),
            "lowest": lowest,
            "fair": fair,
            "ratio": round(lowest / fair, 4),
            "lots": d["lots"],
            "self_median": d["median"],
            "self_roi": round(d["roi"], 4),
            "old_sessions": n_old,
            "est_profit": int(fair * 0.9) - lowest,   # 按公平价九折出手的毛差
        })
    rows.sort(key=lambda r: r["ratio"])
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ratio", type=float, default=0.4, help="买价/公平价 上限")
    ap.add_argument("--min-lots", type=int, default=15, help="在售挂单数下限")
    ap.add_argument("--cap-g", type=float, default=20.0, help="单件买价硬顶（金）")
    ap.add_argument("--json", type=Path, default=None, help="结果落盘路径")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rep = ahd_reader.read_report()
    if not rep or not rep.get("lastScan"):
        print("没有 AHDriver 报告：先在游戏内开拍卖行完成一次扫描")
        return 1
    ls = rep["lastScan"]
    deals = ls.get("deals") or []
    scan_at = int(ls["at"])
    history = load_gugu_history()
    names = load_item_names()
    rows = rescreen(deals, history, names, scan_at,
                    args.ratio, args.min_lots, int(args.cap_g * 10000))

    print(f"扫描 @{ls.get('reason')} seq={ls.get('seq')} 挂单 {ls.get('parsedCount')} → "
          f"自评候选 {len(deals)} → 复筛 {len(rows)}")
    print(f"门槛：买价 ≤ 公平价×{args.ratio}，挂单 ≥{args.min_lots}，单件 ≤{args.cap_g}G\n")
    if not rows:
        print("无候选过筛。")
    for r in rows:
        print(f"{r['itemID']:>7} {r['name'] or '?':<16} "
              f"买 {r['lowest']/10000:7.2f}G  公平 {r['fair']/10000:8.2f}G  "
              f"比 {r['ratio']:.2f}  挂 {r['lots']:>3}  预计毛差 {r['est_profit']/10000:7.2f}G")
    if args.json:
        args.json.write_text(json.dumps({
            "scan": {k: v for k, v in ls.items() if k != "deals"},
            "thresholds": {"ratio": args.ratio, "min_lots": args.min_lots, "cap_g": args.cap_g},
            "rows": rows,
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n已落盘 {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
