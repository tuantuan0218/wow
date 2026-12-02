# -*- coding: utf-8 -*-
"""ahd_probe_reader.py — 判读 AHDriver 探针落盘（/rl 后跑一次即出结论）。

读 WTF/Account/155878451#2/SavedVariables/AHDriver.lua 的：
  · buyProbe.steps   买入探针分步日志
  · db.purchases   成交记录（卖出探针的输入，seq 逐笔 latch）
  · lastScan         扫描代数/版本（判断插件是否已激活）

退出码：0=探针链完整跑通；1=有错误证据；2=未激活/无数据。
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

import ahd_reader  # noqa: E402

VERDICT_OK = 0
VERDICT_ERROR = 1
VERDICT_INACTIVE = 2


def ts(at):
    try:
        return datetime.datetime.fromtimestamp(int(at)).strftime("%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return "?"


def fmt_step(s):
    base = f"  [{ts(s.get('at'))}] {s.get('step'):<20}"
    extra = []
    for k in ("itemID", "channel", "qty", "unit", "amount", "auctionID", "ok", "keys", "attempt"):
        if k in s:
            extra.append(f"{k}={s[k]}")
    detail = s.get("detail")
    line = base
    if extra:
        line += " " + " ".join(extra)
    if detail:
        line += f"  | {detail}"
    return line


def main(argv=None):
    rep = ahd_reader.read_report()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass   # 非 tty（测试重定向）时没有 reconfigure
    if not rep or not rep.get("lastScan"):
        print("未激活：没有 lastScan（插件没 /rl 过或没开过拍卖行）")
        return VERDICT_INACTIVE
    ls = rep["lastScan"]
    print(f"lastScan: v{ls.get('version')} seq={ls.get('seq')} "
          f"@{ts(ls.get('at'))} 挂单 {ls.get('parsedCount')} 候选 {ls.get('dealCount')}")
    if ls.get("version") in ("0.2.0", None):
        print(f"⚠ 落盘还是 v{ls.get('version')}——v0.3.x 未经激活（重登自动加载，或 /rl）；激活与否以 preflight 活体判定为准")
        return VERDICT_INACTIVE

    rc = VERDICT_OK
    errors = rep.get("errors") or []
    if errors:
        rc = VERDICT_ERROR
        print(f"\n== errors（{len(errors)} 条）==")
        for e in errors[-5:]:
            print(f"  [{ts(e.get('at'))}] {e.get('where')}: {e.get('err')}")

    bp = rep.get("buyProbe") or {}
    steps = bp.get("steps") or []
    print(f"\n== buyProbe == done={bp.get('done')} doneSeq={bp.get('doneSeq')} "
          f"candidates={bp.get('candidates')} note={bp.get('note')!r} steps={len(steps)}")
    for s in steps:
        print(fmt_step(s))
    # 判定关键步骤
    names = [s.get("step") for s in steps]
    if "bid_error" in names or "purchase_error" in names or "post_error" in names:
        rc = VERDICT_ERROR
        print("\n结论：探针 API 抛错——看上方对应步骤的 detail（很可能是门2/ADDON_ACTION_FORBIDDEN）")
    elif "purchase_confirmed" in names or "bid_confirmed" in names:
        print("\n结论：买入通道打通 ✓")
    elif "start" in names and "results" not in names and "no_results" not in names:
        print("\n结论：搜索已发出但未等到结果事件（看租期 aborted/timeout）")
    purchases = rep.get("purchases") or []
    if purchases:
        print(f"\n== purchases（{len(purchases)} 笔）==")
        for lp in purchases[-5:]:
            print(f"  seq={lp.get('seq')} [{ts(lp.get('at'))}] {lp.get('itemID')} "
                  f"{lp.get('channel')} unit={lp.get('unit')} qty={lp.get('qty')}")
    posts = [s for s in steps if s.get("step") in ("post_sent", "post_error",
                                                   "sell_skip_bound", "sell_skip_price",
                                                   "sell_give_up", "sell_yield",
                                                   "mail_taken", "mail_take_attempt",
                                                   "mail_skip_api")]
    if posts:
        print(f"卖出侧：{posts[-1].get('step')} {posts[-1].get('detail', '')}")
    elif purchases:
        print("卖出侧：已买入，等待邮件进包后自动挂出（卖出 ticker 10s 轮询）")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
