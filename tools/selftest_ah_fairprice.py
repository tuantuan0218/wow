# -*- coding: utf-8 -*-
"""selftest_ah_fairprice.py — mock jsonl 验证公平价引擎。

v1：跨 scan 中位优先 / p50 回退。
v2：时间加权中位（半衰期）/ MAD 离群过滤（稀疏禁用）/ skew 报告。
"""
import io
import contextlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import ah_fairprice as fp  # noqa: E402

DAY = fp.SECONDS_PER_DAY


def _mk_items(pairs):
    return {str(i): {"n": n, "low": lo, "p25": lo, "med": m, "p75": m, "max": m}
            for i, n, lo, m in pairs}


def main() -> int:
    with tempfile.TemporaryDirectory(dir=str(HERE.parent / ".longtask" / "tmp")) as td:
        hist = Path(td) / "hist.jsonl"
        recs = [
            {"ts": 1000, "market": "|Alliance|cn",
             "items": _mk_items([(1, 10, 100, 1000), (2, 5, 10, 10)])},
            {"ts": 2000, "market": "|Alliance|cn",
             "items": _mk_items([(1, 10, 100, 2000)])},
            {"ts": 3000, "market": "|Neutral|cn",
             "items": _mk_items([(2, 20, 1, 100), (3, 15, 5, 9)])},
        ]
        hist.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
                        encoding="utf-8")
        loaded = fp.load_history(hist)

        # ---------- v1（兼容口径不变） ----------
        f1 = fp.fair_prices_v1(loaded)
        # item1：两 scan med 1000/2000 → 跨 scan 中位 1500（稳健，不受单簿 skew 影响）
        assert f1[1]["fair"] == 1500 and f1[1]["mode"] == "cross_scan_median", f1[1]
        # item2：三 scan med 10/10/100 → 中位 10（离群 scan 被中位吃掉）
        assert f1[2]["fair"] == 55, f1[2]  # 两 scan med [10,100] → 中位 55
        # item3：仅 1 个 scan → p50 回退
        assert f1[3]["fair"] == 9 and f1[3]["mode"] == "latest_p50", f1[3]

        # ---------- v2 ----------
        f2 = fp.fair_prices(loaded, half_life_days=14.0, mad_threshold=3.5,
                            mad_min_samples=3)
        # 单样本 item3：p50 回退不变
        assert f2[3]["fair"] == 9 and f2[3]["mode"] == "latest_p50", f2[3]
        # item1 两样本：med 1000/2000，间隔仅 1000 秒（≈0.01 天）→ 权重近等，
        # 加权中位≈普通中位=1500（排序后累计 w(1000)=0.99943 < total/2 → 取 2000？）
        # 精确核算：w1=0.5^(1000/86400/14)≈0.99943，w2=1.0；累计 w1 < total/2=0.99971
        # → 落在 2000。秒级间隔下加权中位=中位偏新侧，方向正确。
        assert f2[1]["fair"] == 2000 and f2[1]["mode"] == "weighted_median", f2[1]
        assert 0 < f2[1]["min_weight"] < 1, f2[1]

        # 真正的跨天衰减用例：item14 med 1000（30 天前）/2000（最新），
        # half_life=14 → w_old=0.5^(30/14)≈0.2265，累计 0.2265 < total/2=0.6133
        # → fair=2000（旧价被衰减）；v1 会给中位 1500
        recs14 = [
            (100 * DAY, "m", _mk_items([(14, 5, 1000, 1000)])),
            (130 * DAY, "m", _mk_items([(14, 5, 2000, 2000)])),
        ]
        f14 = fp.fair_prices(recs14, half_life_days=14.0)
        assert f14[14]["fair"] == 2000, f14[14]
        assert abs(f14[14]["min_weight"] - 0.2265) < 0.001, f14[14]

        # 全衰减：half_life 极小时权重趋 0 → weighted_median 退化到普通中位
        # （total<=0 兜底走普通 median；3 样本时中位=实际值，与加权中位一致）
        recs3v = [
            (100 * DAY, "m", _mk_items([(15, 5, 1000, 1000)])),
            (101 * DAY, "m", _mk_items([(15, 5, 3000, 3000)])),
            (130 * DAY, "m", _mk_items([(15, 5, 2000, 2000)])),
        ]
        f_decay = fp.fair_prices(recs3v, half_life_days=1e-9)
        assert f_decay[15]["fair"] == 2000, f_decay[15]  # 等权中位=2000
        # 对比：无衰减（half_life 极大）时新旧权重近等 → 也取中位 2000
        f_nodecay = fp.fair_prices(recs3v, half_life_days=1e9)
        assert f_nodecay[15]["fair"] == 2000, f_nodecay[15]

        # ---------- v2 离群 + skew 场景（合成历史） ----------
        # item 9：3 scan，med 100/100/10000（离群 scan ts 最新，权重最大——
        #   v1 中位=100 侥幸对，但加权中位会被拽向 10000；MAD 过滤应剔除 10000）
        # item 10：2 scan med 500/900 → 无过滤（<min_samples），加权中位=500（旧价权重>半）
        # item 11：单 scan → p50 回退
        hist2 = Path(td) / "hist2.jsonl"
        base = 100 * DAY  # 基准 100 天前
        recs2 = [
            {"ts": base + 0 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(9, 50, 100, 100), (10, 5, 500, 500)])},
            {"ts": base + 1 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(9, 50, 100, 100), (10, 5, 900, 900)])},
            {"ts": base + 2 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(9, 50, 100, 10000), (11, 3, 5, 7)])},
        ]
        hist2.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n"
                                 for r in recs2), encoding="utf-8")
        loaded2 = fp.load_history(hist2)
        f2b = fp.fair_prices(loaded2, half_life_days=14.0, mad_threshold=3.5,
                             mad_min_samples=3)
        # item9：MAD 过滤剔除 10000（|10000-100| > 3.5×1.4826×0），等等——MAD=0！
        # meds=[100,100,10000]：median=100，|dev|=[0,0,9900]，MAD=median=0 → 过滤禁用。
        # 这正是稀疏/零 MAD 防御的意义：改用「dev 全 0 除离群」场景验证过滤需 4 样本。
        assert f2b[9]["mad"] == 0.0 and f2b[9]["filtered_scans"] == 0, f2b[9]

        # item12：4 scan med [100,100,100,10000] → MAD=0 仍禁用（中位型数据 MAD 常为 0）
        # item13：4 scan med [100,105,110,10000] → MAD=5，bound=3.5×1.4826×5≈25.9；
        #   |100-107.5|=7.5 ✓ |105-107.5|=2.5 ✓ |110-107.5|=2.5 ✓ |10000-107.5|≫bound 剔除
        recs3 = [
            {"ts": base + 0 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(13, 5, 100, 100)])},
            {"ts": base + 1 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(13, 5, 105, 105)])},
            {"ts": base + 2 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(13, 5, 110, 110)])},
            {"ts": base + 3 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(13, 5, 10000, 10000), (12, 5, 100, 100)])},
            {"ts": base + 4 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(12, 5, 100, 100)])},
            {"ts": base + 5 * DAY, "market": "|Alliance|cn",
             "items": _mk_items([(12, 5, 100, 100)])},
        ]
        hist3 = Path(td) / "hist3.jsonl"
        hist3.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n"
                                 for r in recs3), encoding="utf-8")
        loaded3 = fp.load_history(hist3)
        f2c = fp.fair_prices(loaded3, half_life_days=14.0, mad_threshold=3.5,
                             mad_min_samples=3)
        # item13：10000 被过滤，剩 [100,105,110] 加权中位 → 最新样本 110 权重最大但
        #   100(5d 前权≈0.86)+105(4d 前权≈0.88) 合计压过 110 → fair=105
        assert f2c[13]["filtered_scans"] == 1 and f2c[13]["mad"] == 5.0, f2c[13]
        assert f2c[13]["fair"] == 105, f2c[13]
        # item12：med [100,100,100]（10000 那条属于 item13）→ 3 样本全 100，MAD=0 禁用，
        #   加权中位=100
        assert f2c[12]["fair"] == 100 and f2c[12]["mode"] == "weighted_median", f2c[12]

        # ---------- 候选与 skew 报告（v2） ----------
        # 基于 loaded2：item11 low=7 fair=7 ratio=1 被默认 ratio 筛掉；放宽后入选。
        rows = fp.build_watch_rows(f2b, {11: "测试物"}, ratio=0.9, min_lots=1,
                                   cap_copper=10**9)
        assert any(r["itemID"] == 11 for r in rows)
        report = fp.build_v2_report(f2b, rows, recs2[-1]["ts"], "v2",
                                    {"half_life_days": 14.0})
        assert report["candidate_count"] == len(rows)
        c = [x for x in report["candidates"] if x["itemID"] == 11][0]
        assert c["fair"] == 7 and c["latest_med"] == 7 and c["mode"] == "latest_p50", c

        # min_lots / cap 拦截（v1 原断言保持）
        f1_for_rows = fp.fair_prices_v1(loaded)
        rows = fp.build_watch_rows(f1_for_rows, {3: "测试物"}, ratio=0.4, min_lots=15,
                                   cap_copper=1000000)
        assert all(r["itemID"] != 3 for r in rows)
        assert fp.build_watch_rows(f1_for_rows, {}, ratio=0.9, min_lots=21,
                                   cap_copper=10**9) == []
        assert all(r["itemID"] == 2 for r in
                   fp.build_watch_rows(f1_for_rows, {}, ratio=0.9, min_lots=1,
                                       cap_copper=1))

        # ---------- --json 端到端（v2 落盘；裸跑不写报告） ----------
        outp = Path(td) / "fair.json"
        rep = Path(td) / "report.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = fp.main(["--hist", str(hist), "--json", "--out", str(outp),
                          "--report-out", str(rep)])
        assert rc == 0
        d = json.loads(outp.read_text(encoding="utf-8"))
        assert d["1"]["fair"] == 2000 and d["3"]["mode"] == "latest_p50", d["1"]
        # 裸 --json 不产报告（防空候选覆盖旧报告）
        assert not rep.exists(), "裸 --json 不应写 skew 报告"
        # 参数校验：half-life<=0 直接报错（SystemExit rc=2）
        with contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            try:
                fp.main(["--hist", str(hist), "--half-life", "0"])
                raised = False
            except SystemExit as e:
                raised = e.code != 0
        assert raised, "--half-life 0 应被 argparse 拒绝"

        # ---------- v1 CLI 兼容端到端 ----------
        outp1 = Path(td) / "fair_v1.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = fp.main(["--hist", str(hist), "--engine", "v1", "--json",
                          "--out", str(outp1)])
        assert rc == 0
        d1 = json.loads(outp1.read_text(encoding="utf-8"))
        assert d1["1"]["fair"] == 1500 and d1["1"]["mode"] == "cross_scan_median", d1["1"]
    print("selftest_ah_fairprice OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
