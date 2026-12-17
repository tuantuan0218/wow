# -*- coding: utf-8 -*-
"""fa_innerfire_fixids.py — 补最后一处：auraspellids 填本服真实 ID 列表。
原因：secretUseSpellIDs=true 且 auraspellids 为空 → FA Display.Validate 判
「Enter an exact spell ID」→ Drawable=false → 显示被禁。填上 ID 即过校验，
并直接命中本服自定义 rank（7128/602，PixelBridge.lua:483 实证表）。"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import FIRE, paste_cmd, read, wow_pid  # noqa: E402

IDS_HEAD = "7128,602,588,1004,1005,1006,10892,10893,10894,10895,10896,10897,10898,17081,17082,17083"


def main() -> int:
    pid = wow_pid()
    steps = [
        (f'FA_T=WeakAuras.GetData({FIRE}).triggers[1].trigger '
         f'FA_T.auraspellids={{{IDS_HEAD}}}', None),
        ('FA_T.auraspellids[17]=252862 FA_T.auraspellids[18]=252863 '
         'FA_T.auraspellids[19]=252864 FA_T.secretUseSpellIDs=true '
         'FA_T.secretUseRankSpellIDs=true', None),
        (f'WeakAuras.Add(WeakAuras.GetData({FIRE}))', None),
        (f'FA_V=#WeakAuras.GetData({FIRE}).triggers[1].trigger.auraspellids', 19),
        (f'FA_V=WeakAuras.GetData({FIRE}).triggers[1].trigger.auraspellids[1]', 7128),
        (f'FA_V=WeakAuras.GetData({FIRE}).triggers[1].trigger.secretUseSpellIDs and 1 or 0', 1),
    ]
    for i, (expr, expected) in enumerate(steps, 1):
        paste_cmd(pid, "/script " + expr)
        if expected is None:
            print(f"  [{i}] 已发送")
            continue
        got = read(pid, "FA_V")
        print(f"  [{i}] FA_V = {got!r}（期望 {expected!r}）")
        if got != expected:
            print("[FAIL] 中止")
            return 1
    paste_cmd(pid, "/script FA_T=nil FA_V=nil FA_P=nil FA_C=nil")
    print("[OK] auraspellids 已写入并验证")
    return 0


if __name__ == "__main__":
    sys.exit(main())
