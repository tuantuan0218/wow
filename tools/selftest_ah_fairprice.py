# -*- coding: utf-8 -*-
"""selftest_ah_fairprice.py — ah_fairprice v2 全量自测（市场隔离/保守锚点/时间衰减/
新鲜度熔断/离散拦截/加权分位/legacy 兼容）。全部用固定 now，零时钟依赖。"""
import contextlib
import io
import json
import math
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import ah_fairprice as fp  # noqa: E402


def _mk_items(pairs):
    return {str(i): {"n": n, "low": lo, "p25": p25, "med": m, "p75": p75, "max": m}
            for i, n, lo, p25, m, p75 in pairs}


H = 3600


def _rec(ts, market, quality, pairs):
    """→ load_history 同款 tuple (ts, market, items, quality)。"""
    return (ts, market, _mk_items(pairs), quality)


def _mk_recs():
    return [
        # ts=1000 联盟：item1 med 1000（p25 400）；item2 med 10
        _rec(1000, "CN5 Realm 1 PvP|Alliance|cn", "GOOD",
             [(1, 10, 100, 400, 1000, 1700), (2, 5, 10, 10, 10, 10)]),
        # ts=2000 联盟：item1 med 2000（新扫描，价上行）
        _rec(2000, "CN5 Realm 1 PvP|Alliance|cn", "GOOD",
             [(1, 10, 100, 800, 2000, 3000)]),
        # ts=3000 中立：item2 med 100（同 ID 不同市场，禁止混算）；item3 单样本
        _rec(3000, "|Neutral|cn", "GOOD",
             [(2, 20, 1, 100, 100, 300), (3, 15, 5, 5, 9, 12)]),
    ]


def main() -> int:
    now = 3000 + 1800   # 最新扫描后 30 分钟 → 全市场 FRESH

    # ── 1 市场隔离：item2 联盟(med10) 与 中立(med100) 两个池，互不污染 ──
    fairs, meta = fp.fair_prices_v2(_mk_recs(), now=now)
    assert ("CN5 Realm 1 PvP|Alliance", 2) in fairs and ("?|Neutral", 2) in fairs
    a2 = fairs[("CN5 Realm 1 PvP|Alliance", 2)]
    n2 = fairs[("?|Neutral", 2)]
    assert a2["fair"] != n2["fair"], (a2, n2)
    # 单历史样本（item 不在市场最新扫描里）→ weighted_anchor，fair=anchor(10,10)=10
    assert a2["mode"] == "weighted_anchor" and a2["fair"] == 10, a2
    assert a2["item_latest_ts"] is None, a2
    assert n2["fair"] == int(round(math.exp(0.7 * math.log(100) + 0.3 * math.log(100)))), n2
    # 真 cold_start：item3 的唯一样本 = 市场最新扫描 → fair=anchor(5,9)≈6
    n3 = fairs[("?|Neutral", 3)]
    assert n3["mode"] == "cold_start" and n3["fair"] == int(round(math.exp(0.7 * math.log(5) + 0.3 * math.log(9)))), n3

    # ── 2 保守锚点：item1 联盟历史=[anchor(400,1000)]（最新 ts2000 不入历史）
    #    → book_fair=加权分位 Q0.5，book_exit=Q0.35 ≤ book_fair ──
    f1 = fairs[("CN5 Realm 1 PvP|Alliance", 1)]
    assert f1["hist_samples"] == 1 and f1["samples"] == 2, f1
    assert f1["mode"] == "weighted_anchor"
    assert 0 < f1["exit"] <= f1["fair"] < 2000, f1   # 锚点严格低于中位价
    assert f1["confidence"] == "LOW"                  # 1 份历史样本

    # ── 3 新鲜度：per-market 判定（中立 FRESH；联盟最新 ts2000，同 now 下也 FRESH）──
    assert meta["markets"]["?|Neutral"]["freshness"] == "FRESH"
    assert meta["markets"]["CN5 Realm 1 PvP|Alliance"]["freshness"] == "FRESH"

    # ── 4 过期熔断：now = 最新 +25h → EXPIRED → 0 可执行候选 + blocked ──
    fairs_e, meta_e = fp.fair_prices_v2(_mk_recs(), now=3000 + 25 * H)
    assert all(v["freshness"] == "EXPIRED" for v in meta_e["markets"].values())
    names = {1: "甲", 2: "乙", 3: "丙"}
    rows_e, wmeta_e = fp.build_watch_rows_v2(fairs_e, names, 0.4, 15, 20 * 10000)
    assert rows_e == [] and wmeta_e["blocked"], (rows_e, wmeta_e)

    # ── 5 可执行候选：FRESH + lowest ≤ exit×ratio + lots 足 ──
    #    构造：中立 item3 fair/exit 由单样本 anchor(5,9)≈6.6；另造低价新扫描命中
    recs5 = [
        _rec(1000, "|Alliance|cn", "GOOD", [(9, 40, 5000, 6000, 8000, 9000)]),
        _rec(2000, "|Alliance|cn", "GOOD", [(9, 40, 5000, 6000, 8000, 9000)]),
        _rec(3000, "|Alliance|cn", "GOOD", [(9, 40, 1500, 5500, 8000, 9000)]),  # latest low=1500
    ]
    fairs5, _m5 = fp.fair_prices_v2(recs5, now=3000 + 600)
    rows5, wmeta5 = fp.build_watch_rows_v2(fairs5, {9: "测试珠"}, 0.4, 15, 20 * 10000)
    assert len(rows5) == 1 and rows5[0]["itemID"] == 9, (rows5, wmeta5)
    r0 = rows5[0]
    assert r0["status"] == "ok" and r0["market"] == "?|Alliance"
    assert r0["lowest"] <= r0["exit"] * 0.4 + 1, r0      # 买价 ≤ 保守退出价×0.4
    assert wmeta5["blocked"] is False and wmeta5["rows_count"] == 1

    # ── 6 离散熔断：最新扫描 p75/p25 > 8 → 转 review，不进 rows ──
    recs6 = [
        _rec(1000, "|Alliance|cn", "GOOD", [(77, 40, 5000, 6000, 8000, 9000)]),
        _rec(3000, "|Alliance|cn", "GOOD", [(77, 40, 100, 200, 8000, 4000)]),  # p75/p25=20
    ]
    fairs6, _ = fp.fair_prices_v2(recs6, now=3000 + 600)
    rows6, wmeta6 = fp.build_watch_rows_v2(fairs6, {77: "离散物"}, 0.9, 15, 10**9)
    assert rows6 == [] and wmeta6["review_count"] == 1, (rows6, wmeta6)

    # ── 7 质量权重：SUSPECT 历史扫描权重 0，不影响估值 ──
    recs7 = [
        _rec(1000, "|Alliance|cn", "SUSPECT", [(5, 40, 90000, 90000, 90000, 90000)]),
        _rec(2000, "|Alliance|cn", "GOOD", [(5, 40, 5000, 6000, 8000, 9000)]),
        _rec(3000, "|Alliance|cn", "GOOD", [(5, 40, 5000, 6000, 8000, 9000)]),
    ]
    fairs7, _ = fp.fair_prices_v2(recs7, now=3000 + 600)
    f7 = fairs7[("?|Alliance", 5)]
    # SUSPECT(90G) 权重 0 → 有效历史只剩 GOOD ts2000：fair=anchor(6000,8000)≈6541
    assert f7["hist_samples"] == 2 and f7["samples"] == 3, f7   # 原始计数不变
    assert f7["fair"] == int(round(math.exp(0.7 * math.log(6000) + 0.3 * math.log(8000)))), f7

    # ── 8 加权分位：权重决定中位归属 ──
    assert fp.weighted_quantile([(10, 1), (100, 1)], 0.5) == 10
    assert fp.weighted_quantile([(10, 1), (100, 3)], 0.5) == 100
    assert fp.weighted_quantile([], 0.5) is None
    assert fp.weighted_quantile([(0, 5)], 0.9) == 0        # 全零值也返回

    # ── 9 旧行无 quality 字段 → LEGACY（0.5 权重，可入库可估值但降权）──
    recs9 = [
        _rec(1000, "|Alliance|cn", "LEGACY", [(11, 40, 5000, 6000, 8000, 9000)]),
        _rec(2000, "|Alliance|cn", "GOOD", [(11, 40, 5000, 6000, 8000, 9000)]),
        _rec(3000, "|Alliance|cn", "GOOD", [(11, 40, 5000, 6000, 8000, 9000)]),
    ]
    fairs9, _ = fp.fair_prices_v2(recs9, now=3000 + 600)
    assert fairs9[("?|Alliance", 11)]["hist_samples"] == 2   # LEGACY 仍计入历史

    # ── 10 legacy 对拍兼容：跨 scan 中位口径不变 ──
    loaded = fp.load_history.__wrapped__ if hasattr(fp.load_history, "__wrapped__") else None
    with tempfile.TemporaryDirectory(dir=str(HERE.parent / ".longtask" / "tmp")) as td:
        hist = Path(td) / "hist.jsonl"
        hist.write_text("".join(
            json.dumps({"ts": r[0], "market": r[1], "items": r[2], "quality": r[3]},
                       ensure_ascii=False) + "\n" for r in _mk_recs()), encoding="utf-8")
        recs = fp.load_history(hist)
        assert len(recs) == 3 and recs[0][3] == "GOOD"     # quality 列存在
        legacy = fp.fair_prices(recs)
        # item2 三池混算旧口径：meds = [10(联盟), 100(中立)] → 中位 55
        assert legacy[2]["fair"] == 55, legacy[2]
        # --json 端到端（--now 固定）
        outp = Path(td) / "fair.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = fp.main(["--hist", str(hist), "--json", "--out", str(outp),
                          "--now", str(now)])
        assert rc == 0
        d = json.loads(outp.read_text(encoding="utf-8"))
        assert d["model_version"] == "fair_v2"
        assert "CN5 Realm 1 PvP|Alliance|1" in d["fairs"] and d["fairs"]["?|Neutral|2"]["fair"] == 100

    # ── 11 normalize_market 形态覆盖 ──
    nm = fp.normalize_market("CN5 Realm 1 PvP|Alliance|cn")
    assert nm["side"] == "Alliance" and nm["realm"] == "CN5 Realm 1 PvP"
    assert fp.normalize_market("|Neutral|cn")["side"] == "Neutral"
    assert fp.normalize_market("")["side"] == "UNKNOWN"
    assert fp.normalize_market("|Horde|cn")["mid"] == "?|Horde"

    print("selftest_ah_fairprice OK（v2：11 组断言全绿）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
