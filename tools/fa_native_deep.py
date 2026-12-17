# -*- coding: utf-8 -*-
"""fa_native_deep.py — 深挖坏组 心灵之火 的运行时 native 记录。"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import FIRE, paste_cmd, read, wow_pid  # noqa: E402


def main() -> int:
    pid = wow_pid()
    probes = [
        (f'local g=WeakAuras.GetData("buff") FA_R3=WeakAuras.GetRegion(g.controlledChildren[3]) '
         f'FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.active and 1 or 0',
         "native.active"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and (#(FA_R3.blizzardAuraDisplay.instances or {}) or 0)',
         "native.instances"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.data and 1 or 0',
         "native.data"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.appliedTrigger and 1 or 0',
         "native.appliedTrigger"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.appliedStrata and 1 or 0',
         "native.appliedStrata"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.appliedLevel and 1 or 0',
         "native.appliedLevel"),
        ('FA_V=FA_R3 and (FA_R3:IsShown() and 1 or 0) or -1', "region IsShown"),
        ('FA_V=FA_R3 and (FA_R3:IsVisible() and 1 or 0) or -1', "region IsVisible"),
        ('FA_V=FA_R3 and (FA_R3.blizzardAuraDisplay.hidden and 1 or 0) or -1', "native.hidden"),
        ('FA_V=FA_R3 and (FA_R3:GetParent() and FA_R3:GetParent():IsVisible() and 1 or 0) or -1',
         "parent visible"),
        ('FA_V=FA_R3 and (FA_R3.blizzardAuraDisplay.unit and FA_R3.blizzardAuraDisplay.unit:IsVisible() and 1 or 0) or -1',
         "native.unit visible"),
        ('FA_V=FA_R3 and (FA_R3.blizzardAuraDisplay.unit and tostring(FA_R3.blizzardAuraDisplay.unit) or "no unit")',
         "native.unit"),
        ('FA_V=FA_R3 and (FA_R3.blizzardAuraDisplay.instances and FA_R3.blizzardAuraDisplay.instances[1] '
         'and FA_R3.blizzardAuraDisplay.instances[1].container and FA_R3.blizzardAuraDisplay.instances[1].container:IsVisible() and 1 or 0) or -1',
         "inst1.container visible"),
    ]
    for i, (expr, label) in enumerate(probes, 1):
        paste_cmd(pid, "/script " + expr)
        print(f"  [{i:02d}] {label:22s} = {read(pid, 'FA_V')!r}")
    paste_cmd(pid, "/script FA_R3=nil FA_V=nil")
    return 0


if __name__ == "__main__":
    sys.exit(main())
