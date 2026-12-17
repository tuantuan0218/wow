# -*- coding: utf-8 -*-
"""fa_native_probe.py — 对照实验：能显示的 secretAura(第二份 Inner Fire) vs 不显示的(第一份 心灵之火)。
读运行时 native 记录 / AuraContainer 的存在性、strata、level、可见性。"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import FIRE, paste_cmd, read, wow_pid  # noqa: E402

GOOD_ID = "Forever Auras | Shadow Priest | Reminders | Inner Fire missing"


def main() -> int:
    pid = wow_pid()
    probes = [
        # --- 坏的：第一包 心灵之火（secretAura） ---
        (f'local g=WeakAuras.GetData("buff") FA_R3=WeakAuras.GetRegion(g.controlledChildren[3]) '
         f'FA_V=FA_R3 and type(FA_R3.blizzardAuraDisplay) or "noref"', "BAD record type"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.container and 1 or 0',
         "BAD container exists"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.container '
         'and FA_R3.blizzardAuraDisplay.container:GetFrameStrata() or "?"', "BAD container strata"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.container '
         'and FA_R3.blizzardAuraDisplay.container:GetFrameLevel() or -1', "BAD container level"),
        ('FA_V=FA_R3 and (FA_R3.blizzardAuraDisplay.container:IsVisible() and 1 or 0) or -1',
         "BAD container visible"),
        # --- 好的：第二包 Inner Fire missing（同为 secretAura） ---
        (f'FA_R9=WeakAuras.GetRegion("{GOOD_ID}") '
         'FA_V=FA_R9 and type(FA_R9.blizzardAuraDisplay) or "noref"', "GOOD record type"),
        ('FA_V=FA_R9 and FA_R9.blizzardAuraDisplay and FA_R9.blizzardAuraDisplay.container and 1 or 0',
         "GOOD container exists"),
        ('FA_V=FA_R9 and FA_R9.blizzardAuraDisplay and FA_R9.blizzardAuraDisplay.container '
         'and FA_R9.blizzardAuraDisplay.container:GetFrameStrata() or "?"', "GOOD container strata"),
        ('FA_V=FA_R9 and FA_R9.blizzardAuraDisplay and FA_R9.blizzardAuraDisplay.container '
         'and FA_R9.blizzardAuraDisplay.container:GetFrameLevel() or -1', "GOOD container level"),
        ('FA_V=FA_R9 and (FA_R9.blizzardAuraDisplay.container:IsVisible() and 1 or 0) or -1',
         "GOOD container visible"),
        ('FA_V=FA_R9 and (FA_R9:IsVisible() and 1 or 0) or -1', "GOOD region visible"),
    ]
    for i, (expr, label) in enumerate(probes, 1):
        paste_cmd(pid, "/script " + expr)
        print(f"  [{i:02d}] {label:22s} = {read(pid, 'FA_V')!r}")
    paste_cmd(pid, "/script FA_R3=nil FA_R9=nil FA_V=nil")
    return 0


if __name__ == "__main__":
    sys.exit(main())
