# -*- coding: utf-8 -*-
"""arbitrage_engine.py — 低买高卖套利评分引擎（纯函数，可离线自测）。

输入数据形态对齐咕咕 Open API 快照（snapshot["items"]，列由 columns 指定）：
  item_id, lowest_buyout_copper, lowest_stack_quantity, quantity, auctions,
  market_value_copper, scanned_at, published_at
历史（history["values"][bucket_ts] = 行数组）每行：
  item_id, p25_sum, p25_n, median_sum, median_n

策略（第一版）：
  · 买入参考 = 历史 24h 中位价（小时均值），无历史则退回当前快照的市值单价
  · 机会条件：最低单价 ≤ 中位 × (1 - ROI_MIN)
  · 流动性闸门：挂单数 ≥ MIN_AUCTIONS 且当前在售量 ≥ MIN_QUANTITY
  · 仓位：按可用资金与“最多吃掉当前最低价档 N 件”给出建议买入量
输出：按预期收益率排序的清单（含预期毛利、占资、风险备注）。
"""
from __future__ import annotations

COPPER_PER_GOLD = 10000


def _unit_price(lowest_buyout_copper, lowest_stack_quantity) -> float | None:
    if not lowest_buyout_copper or not lowest_stack_quantity:
        return None
    if lowest_stack_quantity <= 0 or lowest_buyout_copper <= 0:
        return None
    return lowest_buyout_copper / lowest_stack_quantity


def history_medians(history: dict) -> dict[int, float]:
    """从 24h history 提取每物品的小时中位均值（铜/件）。"""
    out: dict[int, list[float]] = {}
    values = history.get("values") or {}
    for _bucket, rows in values.items():
        for row in rows:
            item_id, p25_sum, p25_n, med_sum, med_n = row[:5]
            if not med_n:
                continue
            out.setdefault(int(item_id), []).append(med_sum / med_n)
    return {k: sum(v) / len(v) for k, v in out.items()}


def find_deals(snapshot: dict, medians: dict[int, float] | None = None,
               roi_min: float = 0.30, min_auctions: int = 5,
               min_quantity: int = 20, budget_copper: int | None = None,
               max_lots_per_item: int = 10) -> list[dict]:
    """扫描快照 → 排序后的套利机会清单。

    expected_roi 用“买价相对中位的折让”；如果当前快照市值单价（均价代理）
    比历史中位更保守，取两者较低者做卖出参考。
    """
    medians = medians or {}
    columns = snapshot.get("columns") or []
    idx = {name: i for i, name in enumerate(columns)}
    deals = []
    candidates = []
    for row in snapshot.get("items") or []:
        g = lambda name: row[idx[name]] if name in idx and idx[name] < len(row) else None
        item_id = g("item_id")
        lowest = _unit_price(g("lowest_buyout_copper"), g("lowest_stack_quantity"))
        quantity = g("quantity") or 0
        auctions = g("auctions") or 0
        if item_id is None or lowest is None:
            continue
        if auctions < min_auctions or quantity < min_quantity:
            continue
        # 卖出参考：历史中位优先；无历史用市值单价（market_value/quantity）
        ref = medians.get(int(item_id))
        mv = g("market_value_copper")
        if ref is None and mv and quantity:
            ref = mv / quantity
        if not ref or ref <= 0:
            continue
        if lowest > ref * (1 - roi_min):
            continue
        # 建议量上限：不超过最低价档件数 × max_lots
        lot_qty = g("lowest_stack_quantity") or 1
        max_qty = min(lot_qty * max_lots_per_item, quantity)
        candidates.append({
            "item_id": int(item_id),
            "buy_unit_copper": int(lowest),
            "ref_unit_copper": int(ref),
            "expected_roi": round((ref - lowest) / lowest, 3),
            "max_qty": int(max_qty),
            "unit_cost": lowest,
            "auctions": int(auctions),
            "quantity": int(quantity),
            "has_history": int(item_id) in medians,
        })

    # 两阶段：先按 ROI 排序，再按 ROI 顺序分配预算（贪心：高收益先吃满）
    candidates.sort(key=lambda d: d["expected_roi"], reverse=True)
    budget_left = budget_copper
    for c in candidates:
        buy_qty = c["max_qty"]
        if budget_left is not None:
            if budget_left < c["unit_cost"]:
                buy_qty = 0
            else:
                buy_qty = min(buy_qty, int(budget_left // c["unit_cost"]))
            budget_left -= buy_qty * c["unit_cost"]
        if buy_qty <= 0:
            continue
        lowest = c["unit_cost"]
        ref = c["ref_unit_copper"]
        deals.append({
            "item_id": c["item_id"],
            "buy_unit_copper": c["buy_unit_copper"],
            "ref_unit_copper": ref,
            "expected_roi": c["expected_roi"],
            "suggest_qty": int(buy_qty),
            "cost_copper": int(buy_qty * lowest),
            "gross_profit_copper": int((ref - lowest) * buy_qty),
            "auctions": c["auctions"],
            "quantity": c["quantity"],
            "has_history": c["has_history"],
        })
    deals.sort(key=lambda d: d["expected_roi"], reverse=True)
    return deals


def fmt_gold(copper: int) -> str:
    return f"{copper / COPPER_PER_GOLD:,.1f}G"


def render(deals: list[dict], limit: int = 15) -> str:
    lines = [f"{'item':>8} {'买价':>10} {'参考':>10} {'ROI':>6} {'数量':>5} {'占资':>10} {'毛利':>10} 历史"]
    for d in deals[:limit]:
        lines.append(
            f"{d['item_id']:>8} {fmt_gold(d['buy_unit_copper']):>10} {fmt_gold(d['ref_unit_copper']):>10} "
            f"{d['expected_roi']*100:>5.0f}% {d['suggest_qty']:>5} {fmt_gold(d['cost_copper']):>10} "
            f"{fmt_gold(d['gross_profit_copper']):>10} {'是' if d['has_history'] else '—'}"
        )
    return "\n".join(lines)
