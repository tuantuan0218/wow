# -*- coding: utf-8 -*-
"""ah_fairprice.py — 从 tools/ah_price_history.jsonl 汇总 per-item 公平价。

公平价规则（跨 scan 中位优先）：
  samples >= 2：fair = median(该 item 各 scan 的 med)   ← 跨 scan 中位
  samples <  2：fair = 最近一次 scan 的 med（p50 回退）
（全部为铜。市场不区分——中立/阵营均入池；item 样本本就稀疏，宁多勿漏。）

用法：
    python tools/ah_fairprice.py --json                # 打印全量公平价（stdout JSON）
    python tools/ah_fairprice.py --json --out f.json   # 落盘
    python tools/ah_fairprice.py --watch               # 生成候选 → ahd_watch_sync（dry-run）
    python tools/ah_fairprice.py --watch --apply --deploy
        （复用 ahd_watch_sync 的行格式与其 --apply/--deploy 通道刷 WATCH 表；
         sha/备份/lupa 校验由 ahd_watch_sync 自身逻辑负责，本工具不重复造。）
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

HIST = HERE / "ah_price_history.jsonl"
CAND_OUT = HERE / "ahd_candidates_fairprice.json"


def load_history(path: Path = HIST):
    """jsonl → [(ts, market, items), ...] 按 ts 升序。"""
    recs = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            recs.append((rec["ts"], rec.get("market", ""), rec.get("items", {})))
    recs.sort(key=lambda r: r[0])
    return recs


def fair_prices(recs):
    """→ {itemID: {"fair","samples","mode","latest_med","latest_low","latest_n","name_key"}}"""
    per_item: dict[int, list[tuple[int, dict]]] = {}
    for ts, _mkt, items in recs:
        for iid_s, st in items.items():
            per_item.setdefault(int(iid_s), []).append((ts, st))
    latest_ts = recs[-1][0] if recs else 0
    out = {}
    for iid, samples in per_item.items():
        samples.sort(key=lambda x: x[0])
        meds = [st["med"] for _ts, st in samples]
        if len(meds) >= 2:
            fair = int(round(statistics.median(meds)))
            mode = "cross_scan_median"
        else:
            fair = meds[-1]
            mode = "latest_p50"
        lts, lst = samples[-1]
        out[iid] = {
            "fair": fair,
            "samples": len(meds),
            "mode": mode,
            "latest_ts": lts,
            "latest_med": lst["med"],
            "latest_low": lst["low"],
            "latest_n": lst["n"],
            "latest_is_current": lts == latest_ts,
        }
    return out


def build_watch_rows(fairs, names, ratio: float, min_lots: int, cap_copper: int):
    """从最新 scan 找「显著低于公平价」的候选，行格式与 ahd_watch_sync 对齐。"""
    rows = []
    for iid, f in fairs.items():
        if not f.get("latest_is_current"):
            continue
        lowest, fair = f["latest_low"], f["fair"]
        if fair <= 0 or lowest <= 0:
            continue
        if lowest > fair * ratio or f["latest_n"] < min_lots or lowest > cap_copper:
            continue
        rows.append({
            "itemID": iid,
            "name": names.get(iid, ""),
            "fair": fair,
            "lowest": lowest,
            "ratio": round(lowest / fair, 4),
            "lots": f["latest_n"],
        })
    rows.sort(key=lambda r: r["ratio"])
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hist", type=Path, default=HIST)
    ap.add_argument("--json", action="store_true", help="输出公平价 JSON")
    ap.add_argument("--out", type=Path, default=None, help="--json 落盘路径（默认仅打印）")
    ap.add_argument("--watch", action="store_true", help="生成候选并走 ahd_watch_sync")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--deploy", action="store_true")
    ap.add_argument("--ratio", type=float, default=0.4, help="买价/公平价上限")
    ap.add_argument("--min-lots", type=int, default=15)
    ap.add_argument("--cap-g", type=float, default=20.0, help="单件买价硬顶（金）")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    recs = load_history(args.hist)
    if not recs:
        print("价格史为空：先跑 tools/ah_price_archive.py")
        return 1
    fairs = fair_prices(recs)
    print(f"价格史 {len(recs)} 个 scan，最新 ts={recs[-1][0]}，公平价覆盖 {len(fairs)} 个 item")

    if args.json:
        text = json.dumps({str(k): v for k, v in fairs.items()},
                          ensure_ascii=False, indent=1)
        if args.out:
            args.out.write_text(text, encoding="utf-8")
            print(f"已写 {args.out}")
        else:
            print(text)

    if args.watch:
        from ahd_rescreen import load_item_names
        names = load_item_names()
        rows = build_watch_rows(fairs, names, args.ratio, args.min_lots,
                                int(args.cap_g * 10000))
        print(f"候选 {len(rows)} 条（ratio<={args.ratio}, lots>={args.min_lots}, "
              f"cap<={args.cap_g}G）")
        for r in rows[:20]:
            print(f"  [{r['itemID']}] {r['name']} fair={r['fair']} "
                  f"low={r['lowest']} ratio={r['ratio']} lots={r['lots']}")
        CAND_OUT.write_text(json.dumps({"rows": rows}, ensure_ascii=False),
                            encoding="utf-8")
        print(f"候选已写 {CAND_OUT}")
        cmd = [sys.executable, str(HERE / "ahd_watch_sync.py"),
               "--json", str(CAND_OUT)]
        if args.apply:
            cmd.append("--apply")
        if args.deploy:
            cmd.append("--deploy")
        print(f"→ 转交 ahd_watch_sync：{' '.join(cmd)}")
        return subprocess.call(cmd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
