# -*- coding: utf-8 -*-
"""ah_fairprice.py — 从 tools/ah_price_history.jsonl 估算 per-item 公平价（v2）。

★ v2（2026-12-20，Codex 架构咨询 P0-1/P1-5 落地）：
  相对 v1（跨 scan 中位、全市场混算、无新鲜度）的四处修正：
    1. 市场分池：联盟/部落/中立各自独立估值（normalize_market → mid），
       不再把中立市场的价格混进联盟池（也不再用全局 latest_ts 误杀另一市场新数据）。
    2. 保守锚点：单次扫描的估值点 anchor = exp(0.7·ln(p25) + 0.3·ln(med))
       （几何加权压长尾；最低价=P25 的竞争位挂单不再被误判成 69% 折价）。
    3. 时间衰减 + 有效样本量：w = 2^(-age_h/H) · min(1, √(n/30)) · q，
       book_fair = 加权分位 Q_w(0.50)，book_exit = Q_w(0.35)（历史不含发现候选的
       最新扫描，防自我影响）；N_eff=(Σw)²/Σw² 定置信度 HIGH/MEDIUM/LOW。
    4. 新鲜度熔断：市场最新扫描距今 >--stale-h(2h) → 不可执行候选；
       >--expired-h(24h) → 禁止 WATCH 发布（19 天断供 = 0 条可执行候选）。
       离散熔断：最新扫描 p75/p25 > 8 → 候选转人工复核（不进自动通道）。

  估值三层语义（Codex §2）：
    fair（book_fair）  = 历史订单簿合理挂价 —— 行情观察/卖出参考
    exit（book_exit）  = 保守可兑现价 —— 候选筛选基准（lowest ≤ exit×ratio）
    （buy_ceiling 由买入侧 BUY.ITEM_MAX_RATIO 在插件内取 min(cap) 实现）

用法：
    python tools/ah_fairprice.py --json                # 打印全量公平价（stdout JSON）
    python tools/ah_fairprice.py --json --out f.json   # 落盘
    python tools/ah_fairprice.py --watch               # v2 候选 → ahd_watch_sync（dry-run）
    python tools/ah_fairprice.py --watch --apply --deploy
    python tools/ah_fairprice.py --shadow              # v1 vs v2 双跑对比报告
    python tools/ah_fairprice.py --algo legacy --watch # 旧算法（对拍/回滚用）
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

HIST = HERE / "ah_price_history.jsonl"
CAND_OUT = HERE / "ahd_candidates_fairprice.json"

MODEL_VERSION = "fair_v2"

# 数据质量权重（ah_price_archive v2 写入 quality 字段；旧行缺字段 = LEGACY）
QUALITY_WEIGHT = {"GOOD": 1.0, "LEGACY": 0.5, "SUSPECT": 0.0, "REJECTED": 0.0}
DEFAULT_QUALITY = "LEGACY"          # 旧 jsonl 行没有 quality 字段 → 按 LEGACY 计权
N_REF = 30                          # 挂单数权重参考值（n≥30 记满权）


def load_history(path: Path = HIST):
    """jsonl → [(ts, market, items, quality), ...] 按 ts 升序（兼容无 quality 旧行）。"""
    recs = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            recs.append((rec["ts"], rec.get("market", ""), rec.get("items", {}),
                         rec.get("quality") or DEFAULT_QUALITY))
    recs.sort(key=lambda r: r[0])
    return recs


def normalize_market(raw: str) -> dict:
    """GUGU market 串 → 统一市场标识。

    已知形态："CN5 Realm 1 PvP|Alliance|cn" / "|Alliance|cn" / "|Neutral|cn"。
    mid = "<realm|?>|<Side>"；realm 缺失记 "?"（单账号单服场景下同侧仍同池，
    但保留 realm 语义以便未来多服区分）。
    """
    raw = (raw or "").strip()
    parts = [p.strip() for p in raw.split("|")]
    side = None
    for p in parts:
        low = p.lower()
        if low in ("alliance", "horde", "neutral"):
            side = "Neutral" if low == "neutral" else low.capitalize()
            break
    if side is None:
        side = "UNKNOWN"
    realm = parts[0] if parts and parts[0] else None
    return {"realm": realm, "side": side, "mid": f"{realm or '?'}|{side}", "raw": raw}


def weighted_quantile(pairs, q: float):
    """pairs=[(value, weight>0)] → 加权分位（升序累计权重到 q·Σw）。空/全零 → None。"""
    vals = sorted((v, w) for v, w in pairs if w > 0)
    if not vals:
        return None
    total = sum(w for _, w in vals)
    if total <= 0:
        return None
    target = total * q
    acc = 0.0
    for v, w in vals:
        acc += w
        if acc >= target:
            return int(v)
    return int(vals[-1][0])


def anchor_of(st: dict):
    """单次扫描的保守估值点：exp(0.7·ln p25 + 0.3·ln med)；p25 缺失退 med。"""
    med = st.get("med") or 0
    p25 = st.get("p25") or 0
    if med <= 0:
        return None
    if p25 <= 0:
        return int(med)
    return int(round(math.exp(anchor_of.W_P25 * math.log(p25)
                             + anchor_of.W_MED * math.log(med))))


anchor_of.W_P25 = 0.7
anchor_of.W_MED = 0.3


def _qw(quality: str) -> float:
    return QUALITY_WEIGHT.get((quality or DEFAULT_QUALITY).upper(), 0.5)


def fair_prices_v2(recs, now=None, half_life_h: float = 48.0,
                   stale_h: float = 2.0, expired_h: float = 24.0):
    """v2 公平价。recs = load_history 输出。

    → (fairs, meta)
      fairs: {(mid, itemID): stats}
      meta:  {"markets": {mid: {"latest_ts","age_h","freshness"}}, "generated_at": now}
    """
    now = now if now is not None else time.time()
    by_mkt: dict[str, list] = {}
    for ts, mkt_raw, items, quality in recs:
        mid = normalize_market(mkt_raw)["mid"]
        by_mkt.setdefault(mid, []).append((ts, items, quality))

    markets_meta = {}
    for mid, scans in by_mkt.items():
        latest_ts = max(ts for ts, _, _ in scans)
        age_h = max(0.0, (now - latest_ts) / 3600.0)
        if age_h > expired_h:
            fresh = "EXPIRED"
        elif age_h > stale_h:
            fresh = "STALE"
        else:
            fresh = "FRESH"
        markets_meta[mid] = {"latest_ts": latest_ts, "age_h": round(age_h, 2),
                             "freshness": fresh}

    # (mid, iid) → 样本列表
    pools: dict[tuple, list] = {}
    for mid, scans in by_mkt.items():
        for ts, items, quality in scans:
            qw = _qw(quality)
            for iid_s, st in items.items():
                pools.setdefault((mid, int(iid_s)), []).append(
                    (ts, st, qw, quality))

    fairs = {}
    for (mid, iid), samples in pools.items():
        samples.sort(key=lambda x: x[0])
        mkt_latest = markets_meta[mid]["latest_ts"]
        latest = next((s for s in reversed(samples) if s[0] == mkt_latest), None)
        hist = [s for s in samples if s[0] < mkt_latest]
        # 历史锚点 + 权重（age 相对该市场最新扫描，防「密集扫描刷置信度」另行限权）
        hist_pairs = []
        for ts, st, qw, _q in hist:
            a = anchor_of(st)
            if a is None or qw <= 0:
                continue
            age_h = max(0.0, (mkt_latest - ts) / 3600.0)
            w = (2 ** (-age_h / half_life_h)) * min(1.0, math.sqrt((st.get("n") or 0) / N_REF)) * qw
            hist_pairs.append((a, w))
        mode = None
        if hist_pairs:
            fair = weighted_quantile(hist_pairs, 0.50)
            exit_ = weighted_quantile(hist_pairs, 0.35)
            mode = "weighted_anchor"
        elif latest is not None:
            a = anchor_of(latest[1])
            fair = exit_ = a
            mode = "cold_start"
        else:
            continue
        n_eff = None
        span_days = None
        if hist_pairs:
            sw = sum(w for _, w in hist_pairs)
            n_eff = round((sw * sw) / sum(w * w for _, w in hist_pairs), 2) if sw > 0 else 0.0
            ts_list = [ts for ts, _, _, _ in hist]
            span_days = round((max(ts_list) - min(ts_list)) / 86400.0, 2)
            confidence = "HIGH" if (n_eff >= 6 and (span_days or 0) >= 2) else \
                         ("MEDIUM" if n_eff >= 3 else "LOW")
        else:
            confidence = "LOW"
        lst = latest[1] if latest else (samples[-1][1])
        fairs[(mid, iid)] = {
            "item_id": iid, "market": mid,
            "fair": int(fair or 0), "exit": int(exit_ or 0),
            "samples": len(samples), "hist_samples": len(hist),
            "n_eff": n_eff, "span_days": span_days,
            "confidence": confidence, "mode": mode,
            "latest_ts": mkt_latest,
            "item_latest_ts": latest[0] if latest else None,
            "latest_low": lst.get("low"), "latest_med": lst.get("med"),
            "latest_n": lst.get("n"), "latest_p25": lst.get("p25"),
            "latest_p75": lst.get("p75"),
            "freshness": markets_meta[mid]["freshness"],
            "age_h": markets_meta[mid]["age_h"],
        }
    meta = {"markets": markets_meta, "generated_at": now,
            "model_version": MODEL_VERSION,
            "half_life_h": half_life_h, "stale_h": stale_h, "expired_h": expired_h}
    return fairs, meta


def build_watch_rows_v2(fairs, names, ratio: float, min_lots: int, cap_copper: int):
    """v2 候选：只从 FRESH 市场产可执行行；离散 p75/p25>8 转 review；EXPIRED 一票熔断。

    → (rows, meta)；rows 为空且 meta["blocked"] 真值 = 禁止 WATCH 发布。
    """
    rows = []
    review, stale = 0, 0
    markets_fresh = {}
    for (mid, _iid), f in fairs.items():
        markets_fresh[mid] = f["freshness"]
    any_expired = any(v == "EXPIRED" for v in markets_fresh.values())
    any_fresh = any(v == "FRESH" for v in markets_fresh.values())
    for (_mid, _iid), f in fairs.items():
        if f["freshness"] != "FRESH":
            stale += 1
            continue
        lowest, exit_ = f["latest_low"] or 0, f["exit"] or 0
        if lowest <= 0 or exit_ <= 0:
            continue
        if (f["latest_n"] or 0) < min_lots:
            continue
        if lowest > cap_copper:
            continue
        if lowest > exit_ * ratio:
            continue
        p25, p75 = f["latest_p25"] or 0, f["latest_p75"] or 0
        if p25 > 0 and p75 > 0 and p75 / p25 > 8:
            review += 1          # 极端离散：挂单密度两极分化，转人工复核
            continue
        rows.append({
            "itemID": f["item_id"],
            "name": names.get(f["item_id"], ""),
            "fair": f["fair"], "exit": exit_,
            "lowest": int(lowest),
            "ratio": round(lowest / exit_, 4),
            "lots": f["latest_n"],
            "market": f["market"],
            "confidence": f["confidence"],
            "status": "ok",
        })
    rows.sort(key=lambda r: r["ratio"])
    meta = {
        "model_version": MODEL_VERSION,
        "generated_at": int(time.time()),
        "source_ts": max((f["latest_ts"] for f in fairs.values()), default=0),
        "markets": markets_fresh,
        "any_expired": any_expired,
        "any_fresh": any_fresh,
        "blocked": (not any_fresh) or (any_expired and not rows),
        "block_reason": ("all_markets_expired" if not any_fresh else
                         ("expired_and_no_rows" if any_expired else None)),
        "review_count": review, "stale_items": stale,
        "rows_count": len(rows),
        "ratio": ratio, "min_lots": min_lots,
        "cap_copper": cap_copper,
        "expires_at": 0,   # watch_sync 落 WATCH_META 时补：source_ts + expired_h
    }
    return rows, meta


# ── v1 旧算法（保留用于 --algo legacy / --shadow 对拍）───────────────────────
def fair_prices(recs):
    """[v1] → {itemID: {...}} 跨 scan 中位优先 / p50 回退（全市场混算，仅对拍用）。"""
    per_item: dict[int, list[tuple[int, dict]]] = {}
    for ts, _mkt, items, _q in recs:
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
    """[v1] 从最新 scan 找「显著低于公平价」的候选（旧口径，仅对拍用）。"""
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


# ── CLI ──────────────────────────────────────────────────────────────────────
def _parse_now(s: str | None):
    if not s:
        return None
    s = s.strip()
    if s.isdigit():
        return int(s)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            import datetime as _dt
            return int(_dt.datetime.strptime(s, fmt).timestamp())
        except ValueError:
            continue
    raise SystemExit(f"--now 无法解析：{s}")


def _load_names():
    try:
        from ahd_rescreen import load_item_names
        return load_item_names()
    except Exception as e:  # noqa: BLE001 — 名字表缺失不阻塞估值
        print(f"WARN 物品名表加载失败（继续，名字留空）：{type(e).__name__}: {e}")
        return {}


def _shadow_report(recs, now, args, names):
    fairs_v1 = fair_prices(recs)
    rows_v1 = build_watch_rows(fairs_v1, names, args.ratio, args.min_lots,
                               int(args.cap_g * 10000))
    fairs_v2, meta = fair_prices_v2(recs, now=now, half_life_h=args.half_life_h,
                                    stale_h=args.stale_h, expired_h=args.expired_h)
    rows_v2, wmeta = build_watch_rows_v2(fairs_v2, names, args.ratio, args.min_lots,
                                         int(args.cap_g * 10000))
    # 同 item 同市场对比 fair（v2 exit 另列）
    diffs = []
    by_item_v1 = {f["item_id"] if isinstance(k, tuple) else k: f for k, f in
                  ((k, f) for k, f in fairs_v1.items())}
    v1_by_iid = {}
    for iid, f in fairs_v1.items():
        v1_by_iid.setdefault(iid, []).append(f["fair"])
    for (mid, iid), f in sorted(fairs_v2.items()):
        olds = v1_by_iid.get(iid)
        if not olds:
            continue
        old_fair = int(round(statistics.median(olds)))
        if old_fair > 0 and f["fair"] > 0:
            diffs.append((iid, mid, old_fair, f["fair"], f["exit"],
                          round(f["fair"] / old_fair, 3)))
    diffs.sort(key=lambda d: abs(1 - d[5]))
    print(f"═══ 影子对比 v1(跨scan中位) vs v2(加权锚点) @now={now} ═══")
    print(f"v1 候选 {len(rows_v1)} 条 / v2 可执行候选 {len(rows_v2)} 条"
          f"（review 拦截 {wmeta['review_count']}、stale 跳过 {wmeta['stale_items']}）")
    print(f"市场新鲜度：{json.dumps(wmeta['markets'], ensure_ascii=False)}")
    print(f"blocked={wmeta['blocked']} reason={wmeta['block_reason']}")
    print(f"覆盖 item：v2 {len(fairs_v2)}（按市场分池）")
    print("fair 差异 Top20（|fair_v2/fair_v1-1| 升序）：")
    for iid, mid, old, new, ex, r in diffs[:20]:
        print(f"  [{iid}] {mid} v1={old} v2.fair={new} v2.exit={ex} ratio={r}")
    print(f"共 {len(diffs)} 个可比 item；exit/fair 全局中位 = "
          f"{statistics.median([f['exit']/f['fair'] for f in fairs_v2.values() if f['fair']>0 and f['exit']]) if fairs_v2 else 'NA'}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hist", type=Path, default=HIST)
    ap.add_argument("--json", action="store_true", help="输出公平价 JSON")
    ap.add_argument("--out", type=Path, default=None, help="--json 落盘路径（默认仅打印）")
    ap.add_argument("--watch", action="store_true", help="生成候选并走 ahd_watch_sync")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--deploy", action="store_true")
    ap.add_argument("--ratio", type=float, default=0.4, help="买价/保守退出价上限")
    ap.add_argument("--min-lots", type=int, default=15)
    ap.add_argument("--cap-g", type=float, default=20.0, help="单件买价硬顶（金）")
    ap.add_argument("--algo", choices=("v2", "legacy"), default="v2")
    ap.add_argument("--shadow", action="store_true", help="v1/v2 双跑对比（不改任何文件）")
    ap.add_argument("--now", type=str, default=None, help="新鲜度基准时刻（epoch 秒或 ISO）")
    ap.add_argument("--stale-h", type=float, default=2.0)
    ap.add_argument("--expired-h", type=float, default=24.0)
    ap.add_argument("--half-life-h", type=float, default=48.0)
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    now = _parse_now(args.now)
    recs = load_history(args.hist)
    if not recs:
        print("价格史为空：先跑 tools/ah_price_archive.py")
        return 1
    latest_ts = max(r[0] for r in recs)
    print(f"价格史 {len(recs)} 个 scan，最新 ts={latest_ts}"
          f"（{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(latest_ts))}）")

    if args.shadow:
        return _shadow_report(recs, now or int(time.time()), args, _load_names())

    if args.algo == "legacy":
        fairs = fair_prices(recs)
        print(f"[legacy] 公平价覆盖 {len(fairs)} 个 item")
        if args.json:
            text = json.dumps({str(k): v for k, v in fairs.items()},
                              ensure_ascii=False, indent=1)
            if args.out:
                args.out.write_text(text, encoding="utf-8")
                print(f"已写 {args.out}")
            else:
                print(text)
        if args.watch:
            names = _load_names()
            rows = build_watch_rows(fairs, names, args.ratio, args.min_lots,
                                    int(args.cap_g * 10000))
            CAND_OUT.write_text(json.dumps({"rows": rows}, ensure_ascii=False),
                                encoding="utf-8")
            print(f"候选 {len(rows)} 条（legacy 口径）已写 {CAND_OUT}")
            cmd = [sys.executable, str(HERE / "ahd_watch_sync.py"),
                   "--json", str(CAND_OUT)]
            if args.apply:
                cmd.append("--apply")
            if args.deploy:
                cmd.append("--deploy")
            print(f"→ 转交 ahd_watch_sync：{' '.join(cmd)}")
            return subprocess.call(cmd)
        return 0

    # ── v2 主路径 ──
    fairs, meta = fair_prices_v2(recs, now=now, half_life_h=args.half_life_h,
                                 stale_h=args.stale_h, expired_h=args.expired_h)
    mk_summary = {m: v["freshness"] for m, v in meta["markets"].items()}
    print(f"[v2] 公平价覆盖 {len(fairs)} 池（市场×item），市场新鲜度 {mk_summary}")

    if args.json:
        payload = {"model_version": MODEL_VERSION, "markets": meta["markets"],
                   "fairs": {f"{m}|{i}": f for (m, i), f in fairs.items()}}
        text = json.dumps(payload, ensure_ascii=False, indent=1)
        if args.out:
            args.out.write_text(text, encoding="utf-8")
            print(f"已写 {args.out}")
        else:
            print(text)

    if args.watch:
        names = _load_names()
        rows, wmeta = build_watch_rows_v2(fairs, names, args.ratio, args.min_lots,
                                          int(args.cap_g * 10000))
        # WATCH_META.expires_at：数据自身时效 = source_ts + expired_h
        wmeta["expires_at"] = int(wmeta["source_ts"] + args.expired_h * 3600)
        print(f"候选 {len(rows)} 条可执行（ratio<={args.ratio}, lots>={args.min_lots}, "
              f"cap<={args.cap_g}G；review 拦截 {wmeta['review_count']}，"
              f"非 FRESH 跳过 {wmeta['stale_items']}，blocked={wmeta['blocked']}）")
        for r in rows[:20]:
            print(f"  [{r['itemID']}] {r['name']} fair={r['fair']} exit={r['exit']} "
                  f"low={r['lowest']} ratio={r['ratio']} lots={r['lots']} "
                  f"mkt={r['market']} conf={r['confidence']}")
        CAND_OUT.write_text(json.dumps({"rows": rows, "meta": wmeta},
                                       ensure_ascii=False), encoding="utf-8")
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
