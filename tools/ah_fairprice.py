# -*- coding: utf-8 -*-
"""ah_fairprice.py — 从 tools/ah_price_history.jsonl 汇总 per-item 公平价。

v1 规则（--engine v1，保持兼容）：
  samples >= 2：fair = median(该 item 各 scan 的 med)   ← 跨 scan 中位
  samples <  2：fair = 最近一次 scan 的 med（p50 回退）
（全部为铜。市场不区分——中立/阵营均入池；item 样本本就稀疏，宁多勿漏。）

v2 规则（默认引擎，T4 公平价引擎 v2）：
  1. 时间加权：每个 scan med 按年龄指数衰减，weight = 0.5^(age_days / half_life_days)，
     half_life_days 默认 14（防 19 天前旧价钉死公平价）；age 以最新 scan ts 为基准
     （不用墙钟，保证可复现）。fair = 加权中位（weighted median）。
  2. 离群防御：对 per-item 的各 scan med 做 MAD 过滤（|med - med_of_meds| >
     mad_threshold × 1.4826 × MAD 的 scan 剔除）；样本数 < mad_min_samples 或 MAD=0
     时禁用过滤回退为全样本（样本稀疏时中位本身已稳健，过滤反而易误杀）。
  3. skew 报告：候选逐条输出 fair / 现价(latest_low) / 偏差比 / 衰减权重，
     落 ahd_fairprice_v2_report.json。

用法：
    python tools/ah_fairprice.py --json                # 打印全量公平价（stdout JSON，v2）
    python tools/ah_fairprice.py --engine v1 --json    # v1 口径（兼容对照）
    python tools/ah_fairprice.py --json --out f.json   # 落盘
    python tools/ah_fairprice.py --watch               # 生成候选 → ahd_watch_sync（dry-run）
    python tools/ah_fairprice.py --watch --apply --deploy
        （复用 ahd_watch_sync 的行格式与其 --apply/--deploy 通道刷 WATCH 表；
         sha/备份/lupa 校验由 ahd_watch_sync 自身逻辑负责，本工具不重复造。）
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

HIST = HERE / "ah_price_history.jsonl"
CAND_OUT = HERE / "ahd_candidates_fairprice.json"
REPORT_OUT = HERE / "ahd_fairprice_v2_report.json"

SECONDS_PER_DAY = 86400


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


def weighted_median(values, weights):
    """加权中位：按值排序后累计权重过半处的值。weights 全 0 时退化为普通中位。"""
    pairs = sorted(zip(values, weights), key=lambda p: p[0])
    total = sum(w for _v, w in pairs)
    if total <= 0:
        return int(round(statistics.median([v for v, _w in pairs])))
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc * 2 >= total:
            return int(round(v))
    return int(round(pairs[-1][0]))


def _mad_filter(meds, threshold: float, min_samples: int):
    """对 scan med 序列做 MAD 离群过滤。

    → (保留的 med 列表, 被剔除数, mad)。
    样本 < min_samples 或 MAD=0 时禁用过滤（全样本返回）。
    """
    if len(meds) < min_samples:
        return list(meds), 0, 0.0
    m0 = statistics.median(meds)
    mad = statistics.median([abs(m - m0) for m in meds])
    if mad == 0:
        return list(meds), 0, 0.0
    bound = threshold * 1.4826 * mad
    kept = [m for m in meds if abs(m - m0) <= bound]
    # 中位点本身恒在界内，kept 理论非空；防御式兜底
    if not kept:
        return list(meds), 0, mad
    return kept, len(meds) - len(kept), mad


def fair_prices_v1(recs):
    """v1 口径：samples>=2 跨 scan 中位，否则最近 p50 回退。"""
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


def fair_prices(recs, half_life_days: float = 14.0, mad_threshold: float = 3.5,
                mad_min_samples: int = 3):
    """v2 口径 → {itemID: {..., "weight","age_days","mad","filtered_scans"}}。

    时间衰减权重 = 0.5^(age_days / half_life_days)，age 基准 = 全库最新 scan ts
    （非墙钟，可复现）。samples>=2 走加权中位；==1 仍为 latest_p50 回退。
    """
    per_item: dict[int, list[tuple[int, dict]]] = {}
    for ts, _mkt, items in recs:
        for iid_s, st in items.items():
            per_item.setdefault(int(iid_s), []).append((ts, st))
    latest_ts = recs[-1][0] if recs else 0
    out = {}
    for iid, samples in per_item.items():
        samples.sort(key=lambda x: x[0])
        meds = [st["med"] for _ts, st in samples]
        ages_d = [(latest_ts - ts) / SECONDS_PER_DAY for ts, _st in samples]
        weights = [0.5 ** (a / half_life_days) for a in ages_d]
        filtered_scans = 0
        mad = 0.0
        used = meds
        if len(meds) >= 2:
            used, filtered_scans, mad = _mad_filter(meds, mad_threshold,
                                                    mad_min_samples)
            # 过滤后按 kept 集合同步权重（保持 ts 对应关系）
            med_set = {}
            for m, w, a in zip(meds, weights, ages_d):
                med_set.setdefault(m, []).append((w, a))
            popped = [med_set[m].pop(0) for m in used]
            used_w = [w for w, _a in popped]
            used_a = [a for _w, a in popped]
            fair = weighted_median(used, used_w)
            mode = "weighted_median"
        else:
            used_w = weights
            used_a = ages_d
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
            "age_days": round(used_a[-1] if used_a else 0.0, 2),
            "min_weight": round(min(used_w), 6) if used_w else 0.0,
            "mad": mad,
            "filtered_scans": filtered_scans,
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


def build_v2_report(fairs, rows, latest_ts, engine: str, params: dict):
    """skew 报告：候选逐条 fair / 现价 / 偏差比 / 衰减信息。"""
    cand_items = []
    for r in rows:
        f = fairs[r["itemID"]]
        cand_items.append({
            **r,
            "latest_med": f["latest_med"],
            "skew_ratio": r["ratio"],
            "mode": f["mode"],
            "samples": f["samples"],
            "age_days": f["age_days"],
            "min_weight": f["min_weight"],
            "mad": f["mad"],
            "filtered_scans": f["filtered_scans"],
        })
    return {
        "engine": engine,
        "latest_ts": latest_ts,
        "params": params,
        "candidate_count": len(rows),
        "candidate_ids": sorted(r["itemID"] for r in rows),
        "candidates": cand_items,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hist", type=Path, default=HIST)
    ap.add_argument("--engine", choices=["v1", "v2"], default="v2",
                    help="公平价引擎（默认 v2；v1 兼容对照）")
    ap.add_argument("--half-life", type=float, default=14.0,
                    help="v2 时间衰减半衰期（天）")
    ap.add_argument("--mad-threshold", type=float, default=3.5,
                    help="v2 MAD 离群阈值（×1.4826×MAD）")
    ap.add_argument("--mad-min-samples", type=int, default=3,
                    help="v2 启用 MAD 过滤的最小样本数（稀疏时禁用）")
    ap.add_argument("--report-out", type=Path, default=REPORT_OUT,
                    help="v2 skew 报告落盘路径")
    ap.add_argument("--no-report", action="store_true",
                    help="不写 v2 skew 报告")
    ap.add_argument("--json", action="store_true", help="输出公平价 JSON")
    ap.add_argument("--out", type=Path, default=None, help="--json 落盘路径（默认仅打印）")
    ap.add_argument("--watch", action="store_true", help="生成候选并走 ahd_watch_sync")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--deploy", action="store_true")
    ap.add_argument("--ratio", type=float, default=0.4, help="买价/公平价上限")
    ap.add_argument("--min-lots", type=int, default=15)
    ap.add_argument("--cap-g", type=float, default=20.0, help="单件买价硬顶（金）")
    args = ap.parse_args(argv)
    if args.engine == "v2":
        if args.half_life <= 0:
            ap.error(f"--half-life 必须 > 0（衰减语义），收到 {args.half_life}")
        if args.mad_threshold <= 0:
            ap.error(f"--mad-threshold 必须 > 0，收到 {args.mad_threshold}")
        if args.mad_min_samples < 1:
            ap.error(f"--mad-min-samples 必须 >= 1，收到 {args.mad_min_samples}")

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    recs = load_history(args.hist)
    if not recs:
        print("价格史为空：先跑 tools/ah_price_archive.py")
        return 1
    if args.engine == "v1":
        fairs = fair_prices_v1(recs)
        params = {}
    else:
        fairs = fair_prices(recs, half_life_days=args.half_life,
                            mad_threshold=args.mad_threshold,
                            mad_min_samples=args.mad_min_samples)
        params = {"half_life_days": args.half_life,
                  "mad_threshold": args.mad_threshold,
                  "mad_min_samples": args.mad_min_samples}
    print(f"价格史 {len(recs)} 个 scan，最新 ts={recs[-1][0]}，公平价覆盖 {len(fairs)} 个 item"
          f"（engine={args.engine}）")

    if args.json:
        text = json.dumps({str(k): v for k, v in fairs.items()},
                          ensure_ascii=False, indent=1)
        if args.out:
            args.out.write_text(text, encoding="utf-8")
            print(f"已写 {args.out}")
        else:
            print(text)

    rows = None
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

    # skew 报告仅在 --watch（有候选上下文）时写/更新；裸跑 --json 不覆盖旧报告。
    if args.engine == "v2" and args.watch and not args.no_report:
        report = build_v2_report(fairs, rows or [], recs[-1][0], args.engine,
                                 params)
        args.report_out.write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
        print(f"v2 skew 报告已写 {args.report_out}（候选 {len(rows or [])} 条）")

    if args.watch:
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
