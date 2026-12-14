# -*- coding: utf-8 -*-
"""fa_innerfire_probe.py — 只读探针：回读 心灵之火 子项当前触发器字段。
用法: python -X utf8 tools/fa_innerfire_probe.py [pid]"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import FIRE, paste_cmd, read, wow_pid  # noqa: E402


def main() -> int:
    pid = wow_pid()
    probes = [
        ('WeakAuras.GetData(%s) and 1 or 0' % FIRE, "child exists"),
        ('FA_C and 1 or 0', "FA_C set"),
        ('WeakAuras.GetData(%s).triggers[1].trigger.type or "NIL"' % FIRE, "type"),
        ('WeakAuras.GetData(%s).triggers[1].trigger.event or "NIL"' % FIRE, "event"),
        ('WeakAuras.GetData(%s).triggers[1].trigger.secretShowOn or "NIL"' % FIRE, "secretShowOn"),
        ('WeakAuras.GetData(%s).triggers[1].trigger.auraRankSpellIDs and 1 or 0' % FIRE, "rankIDs"),
        ('WeakAuras.GetData(%s).triggers[1].trigger.spellName or 0' % FIRE, "spellName"),
        ('WeakAuras.GetData(%s).triggers[1].trigger.auraspellids and 1 or 0' % FIRE, "auraspellids"),
    ]
    for expr, label in probes:
        line = "/script FA_V2=" + expr
        paste_cmd(pid, line)
        print(f"  {label:14s} FA_V2 = {read(pid, 'FA_V2')!r}")
    paste_cmd(pid, "/script FA_V2=nil FA_C=nil")
    return 0


if __name__ == "__main__":
    sys.exit(main())
