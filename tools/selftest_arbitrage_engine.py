# -*- coding: utf-8 -*-
"""arbitrage_engine 自测：合成快照+历史 → 断言筛选/排序/预算/格式化。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from arbitrage_engine import find_deals, history_medians, render, fmt_gold  # noqa: E402

SNAP = {
    "columns": ["item_id", "lowest_buyout_copper", "lowest_stack_quantity",
                "quantity", "auctions", "market_value_copper"],
    "items": [
        # 好机会：最低 20g，中位 80g，流动性足
        [7078, 200000, 1, 500, 30, 400000000],
        # ROI 不够：最低 65g vs 中位 80g（折让 18.75% < 30%）
        [12360, 650000, 1, 300, 20, 240000000],
        # 流动性不足：挂单只有 3 条
        [3577, 100000, 1, 10, 3, 12000000],
        # 无历史、市值单价 90g → 最低 30g → ROI 66%
        [999999, 300000, 1, 100, 15, 900000000],
    ],
}

HIST = {
    "values": {
        1000000: [
            [7078, 7000000, 10, 8000000, 10],   # 黑莲花 24h 中位均值 80g
            [12360, 7800000, 8, 8000000, 8],    # 奥金锭 80g
        ],
        1003600: [
            [7078, 7200000, 9, 8100000, 9],
        ],
    }
}


def main():
    med = history_medians(HIST)
    # 桶内中位=合计/次数：b1=800000/10=800000, b2=8100000/9=900000 → 均值 850000
    assert med[7078] == (8000000 / 10 + 8100000 / 9) / 2, med
    assert 12360 in med
    print("[1/3] history_medians OK:", {k: round(v / 10000, 1) for k, v in med.items()}, "金")

    deals = find_deals(SNAP, med, roi_min=0.30, min_auctions=5, min_quantity=20,
                       budget_copper=50000000)  # 5000G
    ids = [d["item_id"] for d in deals]
    # 12360 中位实际= 8000000/8=100g，(100-65)/65=0.538>0.3 → 也入选
    assert ids == [999999, 7078, 12360], f"得 {ids}"
    # 排序：999999 无历史→市值单价 900g vs 买 30g → ROI 29.0；7078 3.25；12360 0.538
    assert deals[0]["expected_roi"] == 29.0, deals[0]
    assert deals[1]["expected_roi"] == 3.25, deals[1]
    assert abs(deals[2]["expected_roi"] - 0.538) < 0.01, deals[2]
    d1 = deals[1]
    assert d1["has_history"] is True and deals[0]["has_history"] is False
    # 7078：预算充足 → 建议 10 组 × 1 件 = 10 件
    assert d1["suggest_qty"] == 10, d1
    assert d1["cost_copper"] == 2000000
    assert d1["gross_profit_copper"] == 6500000  # (85g-20g)*10
    print("[2/3] find_deals OK（筛选/排序/历史标记）")

    # 预算约束：380G → 999999 吃掉 3000G(10件)，剩 800G 买 4 件 7078
    deals2 = find_deals(SNAP, med, budget_copper=3800000)  # 380G：999999 吃 300G，剩 80G
    top = next(d for d in deals2 if d["item_id"] == 7078)
    assert top["suggest_qty"] == 4, top
    assert top["cost_copper"] == 800000
    print("[3/3] 预算约束 OK：", render(deals2, limit=3).splitlines()[1])

    assert fmt_gold(1234567) == "123.5G"
    print("\nALL 3 PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
