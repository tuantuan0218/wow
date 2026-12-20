# -*- coding: utf-8 -*-
"""ah_price_archive.py — 从 GUGU.lua 的 AuctionArbitrageDB.scans 构建拍卖行价格史（v2）。

★ v2（2026-12-20，Codex 架构咨询 P0-3 落地）：
    1. 真流式：逐 scan 产出即处理（v1 的 list(iter_scan_blocks) 整库进内存）。
    2. 幂等前置：已导入的 (ts|market) 在 parse_data 之前跳过（不再白拆几十万挂单）。
    3. 默认归档**全部未导入** scan（v1 默认只取最后一个，且假设末元素最新——已废弃；
       需要「只取最新」用 --once）。
    4. 完整性校验 → 质量分级 quality ∈ GOOD/LEGACY/SUSPECT（REJECTED 不落盘）：
       - ts 非法/未来时间 → REJECTED
       - data 空或「挂单>0 但 0 条可解析」→ REJECTED
       - full=false（非全量快照）→ SUSPECT（公平价权重 0，不入正式估值）
       - item 覆盖数 < 同市场既往中位 60% → SUSPECT（快照完整性存疑）
       - 元数据缺失（无 full/listingCount 键）→ LEGACY（公平价降权 0.5）
    5. 行格式升级（向后兼容）：新增 quality/full/listing_count 字段；
       ts/market/items 语义不变，旧消费者零改动。

源结构（2026-12-19 实勘，74.6MB）：
    AuctionArbitrageDB = { ..., ["scans"] = { { ...scan 元素... }, ... } }
    scan 元素为扁平表，关键字段：
      ["timestamp"]  = unix 秒（解析完成时刻；与 parseCompletedAt 相同）
      ["receivedAt"] = unix 秒（收到原始数据时刻）
      ["market"]     = "CN5 Realm 1 PvP|Alliance|cn" / "|Alliance|cn" / "|Neutral|cn"
      ["listingCount"] / ["full"] / ["addonVersion"] / ["build"] 等
      ["data"]       = 单行巨串，挂单以 ';' 分隔，每条 "itemID:stack:unit:0:1"
                       （unit = 单件买价，铜；stack = 堆叠数量）

输出：tools/ah_price_history.jsonl，每行
    {"ts": int, "market": str, "items": {itemID: {"n","low","p25","med","p75","max"}},
     "quality": str, "full": bool|null, "listing_count": int|null}
幂等：jsonl 中已存在的 (ts, market) 跳过（ts 相同但市场不同仍写入，防中立市场被吞）。

用法：
    python tools/ah_price_archive.py            # 归档全部未导入 scan（默认，幂等）
    python tools/ah_price_archive.py --once     # 只归档最新的一个未导入 scan
    python tools/ah_price_archive.py --json -   # 打印本次写入摘要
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


def find_gugu_sv() -> Path | None:
    """默认路径失效时自动发现 GUGU.lua（账号目录会因换装流程改名）。

    扫 D:/World of Warcraft/*/WTF/Account/*/SavedVariables/GUGU.lua，
    取 mtime 最新一份；找不到返回 None（--src 显式指定仍可用）。
    """
    roots = []
    for wow_root in ("D:/World of Warcraft/_forever_", "D:/World of Warcraft/_retail_",
                     "D:/World of Warcraft/_classic_titan_", "D:/World of Warcraft/_classic_"):
        p = Path(wow_root)
        if p.is_dir():
            roots.append(p)
    cands: list[Path] = []
    for root in roots:
        acct_glob = root / "WTF" / "Account"
        if acct_glob.is_dir():
            cands.extend(acct_glob.glob("*/SavedVariables/GUGU.lua"))
    if not cands:
        return None
    return max(cands, key=lambda p: p.stat().st_mtime)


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


# ── v2 完整性校验 → 质量分级 ────────────────────────────────────────────────
def _parse_bool(v: str) -> bool | None:
    s = (v or "").strip().strip('"').lower()
    if s in ("true", "1"):
        return True
    if s in ("false", "0"):
        return False
    return None


def _parse_int(v: str) -> int | None:
    s = (v or "").strip().strip('"')
    try:
        return int(s)
    except ValueError:
        return None


def validate_scan(scan: dict, rec: dict, coverage_history: list[int]) -> tuple[str, list[str]]:
    """→ (quality, reasons)。quality ∈ GOOD/LEGACY/SUSPECT（REJECTED 由调用方先行判定）。

    coverage_history：同市场既往 scan 的 item 覆盖数列表（不含本次）。
    """
    reasons: list[str] = []
    has_meta = ("full" in scan) or ("listingCount" in scan)
    full = _parse_bool(scan.get("full", ""))
    listing_count = _parse_int(scan.get("listingCount", ""))

    # 挂单>0 但 0 条可解析 → 字段格式变化，绝不入库
    if rec is not None:
        n_lots = sum(st["n"] for st in rec["items"].values())
        if n_lots == 0:
            return "REJECTED", ["data 非空但 0 条挂单可解析"]

    # item 覆盖完整性：低于同市场既往中位 60% → SUSPECT
    n_items = len(rec["items"]) if rec else 0
    if coverage_history and n_items < 0.6 * (statistics.median(coverage_history) or 0):
        reasons.append(f"item 覆盖 {n_items} < 既往中位 60%"
                       f"（{statistics.median(coverage_history):.0f}）")

    # 非全量快照 → 不入正式估值（fairprice 权重 0）
    if full is False:
        reasons.append("full=false（非全量快照）")

    if not has_meta:
        reasons.append("元数据缺失（无 full/listingCount）")
        quality = "LEGACY"
    elif reasons:
        quality = "SUSPECT"
    else:
        quality = "GOOD"
    # LEGACY + 其他疑点并存时升级 SUSPECT
    if quality == "LEGACY" and len(reasons) > 1:
        quality = "SUSPECT"
    return quality, reasons


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=GUGU_SV)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--all", action="store_true", help="归档全部未导入 scan（默认行为，幂等）")
    ap.add_argument("--once", action="store_true", help="只归档最新的一个未导入 scan")
    ap.add_argument("--json", action="store_true", help="打印本次写入摘要")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    t0 = time.time()
    src = args.src
    if src == GUGU_SV and not src.exists():
        alt = find_gugu_sv()
        if alt:
            print(f"默认路径失效（账号目录可能已改名），自动切换：{alt}")
            src = alt
        else:
            print(f"FAIL 找不到 GUGU.lua（默认 {GUGU_SV} 不存在，"
                  f"WTF/Account/*/SavedVariables 也无）——源文件可能在外接盘，用 --src 指定")
            return 2
    done = existing_keys(args.out)
    now = int(time.time())

    # 同市场既往 item 覆盖数（用于完整性校验）：先流式扫一遍元数据+聚合计数
    # （内存只留 per-scan 标量与已聚合的「候选行」，单 scan 聚合 O(挂单数) 峰值）
    written = skipped_imported = skipped_rejected = 0
    candidates: list[tuple[str, dict, dict, str, list[str]]] = []   # (key, rec, scan, quality, reasons)
    coverage_by_mkt: dict[str, list[int]] = {}
    n_scans = 0
    for scan in iter_scan_blocks(src):
        n_scans += 1
        ts_raw = scan.get("timestamp") or scan.get("receivedAt") or ""
        try:
            ts = int(ts_raw)
        except ValueError:
            skipped_rejected += 1
            print(f"REJECTED：ts 非法（{ts_raw!r}）")
            continue
        market = (scan.get("market") or "").strip('"')
        key = f"{ts}|{market}"
        if key in done:
            skipped_imported += 1
            continue                       # ★ 幂等前置：parse_data 之前跳过
        if ts > now + 600:
            skipped_rejected += 1
            print(f"REJECTED：ts={ts} 在未来（now={now}）")
            continue
        data = scan.get("data", "").strip('"')
        if not data:
            skipped_rejected += 1
            print(f"REJECTED：ts={ts} market={market} data 为空")
            continue
        rec = aggregate(scan)
        if rec is None:
            skipped_rejected += 1
            print(f"REJECTED：ts={ts} 缺 timestamp/data")
            continue
        cov_hist = coverage_by_mkt.get(market, [])
        quality, reasons = validate_scan(scan, rec, cov_hist)
        if quality == "REJECTED":
            skipped_rejected += 1
            print(f"REJECTED：ts={ts} market={market} {reasons}")
            continue
        coverage_by_mkt.setdefault(market, []).append(len(rec["items"]))
        candidates.append((key, rec, scan, quality, reasons))

    # --once：只写最新的一个（按 ts 排序取末位）
    targets = candidates
    if args.once and candidates:
        targets = [max(candidates, key=lambda c: c[1]["ts"])]

    for key, rec, scan, quality, reasons in targets:
        if key in done:
            continue
        full = _parse_bool(scan.get("full", ""))
        listing_count = _parse_int(scan.get("listingCount", ""))
        out_rec = {**rec, "quality": quality,
                   "full": full, "listing_count": listing_count}
        with args.out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(out_rec, ensure_ascii=False,
                               separators=(",", ":")) + "\n")
        done.add(key)
        written += 1
        n_items = len(rec["items"])
        note = f"（{'; '.join(reasons)}）" if reasons else ""
        print(f"已归档[{quality}]：ts={rec['ts']} market={rec['market'] or '(空)'} "
              f"items={n_items}{note}")

    print(f"解析完成：{n_scans} 个 scan，耗时 {time.time()-t0:.1f}s；"
          f"写入 {written}，已导入跳过 {skipped_imported}，REJECTED {skipped_rejected}")
    if args.json:
        union: set[str] = set()
        tss: list[int] = []
        mkts: list[str] = []
        for _key, rec, _scan, _quality, _r in candidates:
            union.update(rec["items"].keys())
            tss.append(rec["ts"])
            mkts.append(rec["market"])
        print(json.dumps({
            "scans_seen": n_scans,
            "candidates": len(candidates),
            "written": written,
            "items_covered": len(union),
            "latest_ts": max(tss) if tss else None,
            "markets": sorted(set(mkts)),
        }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
