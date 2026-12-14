# -*- coding: utf-8 -*-
"""fa_innerfire_verify.py — 心灵之火修复终验（读回全部关键字段 + 清理临时全局）。"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import FIRE, paste_cmd, read, wow_pid  # noqa: E402


def main() -> int:
    pid = wow_pid()
    checks = [
        ('WeakAuras.GetData("buff").limit', 12, "group limit"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.type', "secretAura", "type"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.event', "Health", "event"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.secretShowOn', "showOnMissing", "showOn"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.auraRankSpellIDs[1]', "心灵之火", "rankID[1]"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.secretUseRankSpellIDs and 1 or 0', 1, "useRankIDs"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.secretUseSpellIDs and 1 or 0', 0, "useExactIDs"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.spellName or 0', 0, "spellName cleared"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.use_percenthealth and 1 or 0', 0, "no health filter"),
        (f'WeakAuras.GetData({FIRE}).triggers[1].trigger.use_threatpct and 1 or 0', 0, "no threat filter"),
    ]
    bad = 0
    for expr, expected, label in checks:
        paste_cmd(pid, "/script FA_V=" + expr)
        got = read(pid, "FA_V")
        ok = got == expected
        bad += 0 if ok else 1
        print(f"  {'OK ' if ok else 'FAIL'} {label:18s} = {got!r}（期望 {expected!r}）")
    paste_cmd(pid, "/script FA_P=nil FA_V=nil FA_V2=nil FA_V3=nil FA_C=nil")
    print("[verify] 临时全局已清理" if bad == 0 else f"[verify] {bad} 项不符")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
