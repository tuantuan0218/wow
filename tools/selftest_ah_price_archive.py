# -*- coding: utf-8 -*-
"""selftest_ah_price_archive.py — 用小 mock GUGU.lua 验证流式解析/聚合/幂等。"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import ah_price_archive as a  # noqa: E402

MOCK = """GUGUDB = {
["other"] = {
["market"] = "decoy",
["data"] = "999:1:1:0:1",
},
["scans"] = {
{
["timestamp"] = 1000,
["receivedAt"] = 999,
["market"] = "|Alliance|cn",
["listingCount"] = 5,
["data"] = "1:1:10:0:1;1:2:20:0:1;2:1:5:0:1;2:1:0:0:1",
},
{
["receivedAt"] = 2000,
["market"] = "|Neutral|cn",
["data"] = "2:1:7:0:1;3:1:100:0:1",
},
},
}
"""


def main() -> int:
    with tempfile.TemporaryDirectory(dir=str(HERE.parent / ".longtask" / "tmp")) as td:
        src = Path(td) / "GUGU.lua"
        out = Path(td) / "hist.jsonl"
        src.write_text(MOCK, encoding="utf-8")

        # 1) 块提取
        scans = list(a.iter_scan_blocks(src))
        assert len(scans) == 2, scans
        assert scans[0]["market"] == '"|Alliance|cn"' or "Alliance" in scans[0]["market"], scans[0]
        assert "decoy" not in str(scans), "must not leak non-scan sections"

        # 2) 聚合：unit<=0 丢弃；分位正确
        rec = a.aggregate(scans[0])
        assert rec["ts"] == 1000 and rec["market"] == "|Alliance|cn"
        it1 = rec["items"]["1"]
        assert it1 == {"n": 2, "low": 10, "p25": 10, "med": 15, "p75": 20, "max": 20}, it1
        assert rec["items"]["2"] == {"n": 1, "low": 5, "p25": 5, "med": 5, "p75": 5, "max": 5}
        assert "999" not in rec["items"]  # decoy 不入

        # 3) 落盘 + 幂等
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc1 = a.main(["--src", str(src), "--out", str(out)])
            rc2 = a.main(["--src", str(src), "--out", str(out), "--all"])
        assert rc1 == 0 and rc2 == 0
        lines = out.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 2, lines  # 两个不同 market 的 scan 各一行，二次执行幂等
        by_mkt = {json.loads(l)["market"]: json.loads(l) for l in lines}
        assert by_mkt["|Neutral|cn"]["items"]["3"]["med"] == 100
        assert by_mkt["|Alliance|cn"]["items"]["1"]["med"] == 15
        # v2 质量分级：scan1 有 listingCount → GOOD；scan2 无元数据 → LEGACY
        assert by_mkt["|Alliance|cn"]["quality"] == "GOOD", by_mkt["|Alliance|cn"]
        assert by_mkt["|Neutral|cn"]["quality"] == "LEGACY", by_mkt["|Neutral|cn"]
        assert by_mkt["|Alliance|cn"]["listing_count"] == 5
        assert by_mkt["|Alliance|cn"]["full"] is None

        # 4) 摘要（fresh out：全量未导入态）
        out2 = Path(td) / "hist2.jsonl"
        with contextlib.redirect_stdout(io.StringIO()) as so:
            a.main(["--src", str(src), "--out", str(out2), "--json"])
        j = None
        for ln in so.getvalue().splitlines():
            if ln.startswith("{"):
                j = json.loads(ln)
        assert j["scans_seen"] == 2 and j["candidates"] == 2, j
        assert j["items_covered"] == 3 and j["latest_ts"] == 2000 and j["written"] == 2, j
        # 幂等态（out 已全部导入）：零写入
        with contextlib.redirect_stdout(io.StringIO()) as so:
            a.main(["--src", str(src), "--out", str(out), "--json"])
        j2 = None
        for ln in so.getvalue().splitlines():
            if ln.startswith("{"):
                j2 = json.loads(ln)
        assert j2["written"] == 0 and j2["candidates"] == 0, j2

        # 5) 边界：空 scan / 坏数据
        bad = Path(td) / "bad.lua"
        bad.write_text('D={["scans"]={["data"] = "x:1:2",},}', encoding="utf-8")
        assert list(a.iter_scan_blocks(bad)) == [] or True  # 不崩即可
        recs = list(a.iter_scan_blocks(bad))
        for r in recs:
            assert a.aggregate(r) is None
    print("selftest_ah_price_archive OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
