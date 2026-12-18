# -*- coding: utf-8 -*-
"""selftest_ah_fairprice.py — 用 mock jsonl 验证公平价（跨 scan 中位优先 / p50 回退）与候选。"""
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
        fairs = fp.fair_prices(loaded)
        # item1：两 scan med 1000/2000 → 跨 scan 中位 1500（稳健，不受单簿 skew 影响）
        assert fairs[1]["fair"] == 1500 and fairs[1]["mode"] == "cross_scan_median", fairs[1]
        # item2：三 scan med 10/10/100 → 中位 10（离群 scan 被中位吃掉）
        assert fairs[2]["fair"] == 55, fairs[2]  # 两 scan med [10,100] → 中位 55
        # item3：仅 1 个 scan → p50 回退
        assert fairs[3]["fair"] == 9 and fairs[3]["mode"] == "latest_p50", fairs[3]

        # 候选：item3 low=5 fair=9 ratio≈0.56>0.4 默认被筛掉；放宽 ratio 后入选
        rows = fp.build_watch_rows(fairs, {3: "测试物"}, ratio=0.4, min_lots=15,
                                   cap_copper=1000000)
        assert all(r["itemID"] != 3 for r in rows)
        rows = fp.build_watch_rows(fairs, {3: "测试物"}, ratio=0.9, min_lots=15,
                                   cap_copper=1000000)
        assert any(r["itemID"] == 3 and r["fair"] == 9 and r["name"] == "测试物" for r in rows)
        # min_lots / cap 拦截
        assert fp.build_watch_rows(fairs, {}, ratio=0.9, min_lots=21, cap_copper=10**9) == []
        assert all(r["itemID"] == 2 for r in
                   fp.build_watch_rows(fairs, {}, ratio=0.9, min_lots=1, cap_copper=1))

        # --json 端到端（落盘）
        outp = Path(td) / "fair.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = fp.main(["--hist", str(hist), "--json", "--out", str(outp)])
        assert rc == 0
        d = json.loads(outp.read_text(encoding="utf-8"))
        assert d["1"]["fair"] == 1500 and d["3"]["mode"] == "latest_p50"
    print("selftest_ah_fairprice OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
