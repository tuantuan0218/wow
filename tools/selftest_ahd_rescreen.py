# -*- coding: utf-8 -*-
"""ahd_rescreen.py 纯函数测试（不读真游戏文件，不联网）。

覆盖：
  1. fair_price 排除当轮自身（避免自我印证），只用旧会话
  2. fair_price 无旧会话 → None（该物品不被复筛）
  3. rescreen 三重门槛：ratio / min_lots / cap 任一不过即剔除
  4. itemCatalog 解码：'s' 前缀 + 奇数长度补 'e'（CJK 首字节高半字节被吃）
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import ahd_rescreen as R  # noqa: E402

# ── 1/2：公平价只认旧会话 ───────────────────────────────────────────────────
hist = {1000: 50000, 2000: 70000, 3000: 999999}
fair, n = R.fair_price(hist, scan_at=3000)
assert n == 2, n
assert fair == 60000, fair            # median(50000, 70000)
fair0, n0 = R.fair_price({5000: 100}, scan_at=3000)
assert fair0 is None and n0 == 0, (fair0, n0)
print("[1/2] fair_price 排除当轮自身 + 无旧会话返回 None OK")

# ── 3：三重门槛 ─────────────────────────────────────────────────────────────
history = {
    10: {1000: 100000},   # 公平 100000 → 上限 40000
    11: {1000: 100000},
    12: {1000: 100000},
    13: {1000: 100000},
}
names = {10: "过筛品", 11: "太贵", 12: "挂单太少", 13: "超硬顶"}
deals = [
    {"itemID": 10, "lowest": 30000, "median": 90000, "lots": 20, "roi": 0.66},   # 过
    {"itemID": 11, "lowest": 45000, "median": 90000, "lots": 20, "roi": 0.5},    # ratio 0.45 > 0.4
    {"itemID": 12, "lowest": 30000, "median": 90000, "lots": 5, "roi": 0.66},    # lots < 15
    {"itemID": 13, "lowest": 2500000, "median": 9000000, "lots": 20, "roi": 0.72},  # >20G 且 ratio 过
    {"itemID": 99, "lowest": 1000, "median": 9000, "lots": 20, "roi": 0.88},     # 无历史 → 剔除
]
rows = R.rescreen(deals, history, names, scan_at=2000, ratio=0.4, min_lots=15, cap_copper=200000)
assert [r["itemID"] for r in rows] == [10], rows
assert rows[0]["name"] == "过筛品"
assert rows[0]["est_profit"] == int(100000 * 0.9) - 30000
print("[3] 三重门槛（ratio/lots/cap）+ 无历史剔除 OK")

# ── 4：itemCatalog 解码 ────────────────────────────────────────────────────
sample = '45,se4be8de4bb8ee8a1ace8a1a3;13468,se9bb91e88eb2e88ab1;999,-;888,s'
tmp = HERE / "_tmp_catalog_test.lua"
tmp.write_text('GUGUDB = {\n["itemCatalog"] = "%s",\n}\n' % sample, encoding="utf-8")
try:
    got = R.load_item_names(tmp)
    assert got.get(45) == "侍从衬衣", got.get(45)
    assert got.get(13468) == "黑莲花", got.get(13468)
    assert 999 not in got and 888 not in got
finally:
    tmp.unlink(missing_ok=True)
print("[4] itemCatalog 解码（奇数长度补 e）OK")

print("\nALL 4 PASS")
