# -*- coding: utf-8 -*-
"""fa_layer_probe.py — 实测 buff 组 心灵之火(原生容器) vs 普通帧 的 strata/level/位置。"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import FIRE, paste_cmd, read, wow_pid  # noqa: E402


def main() -> int:
    pid = wow_pid()
    probes = [
        ('local g=WeakAuras.GetData("buff") FA_R3=WeakAuras.GetRegion(g.controlledChildren[3]) '
         'FA_V=FA_R3 and FA_R3:GetFrameStrata() or "noref"', "fire region strata"),
        ('FA_V=FA_R3 and FA_R3:GetFrameLevel() or -1', "fire region level"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.container '
         'and FA_R3.blizzardAuraDisplay.container:GetFrameStrata() or "?"', "fire container strata"),
        ('FA_V=FA_R3 and FA_R3.blizzardAuraDisplay and FA_R3.blizzardAuraDisplay.container '
         'and FA_R3.blizzardAuraDisplay.container:GetFrameLevel() or -1', "fire container level"),
        ('FA_V=FA_R3 and (FA_R3:IsVisible() and 1 or 0) or -1', "fire region visible"),
        ('local g=WeakAuras.GetData("buff") FA_R6=WeakAuras.GetRegion(g.controlledChildren[6]) '
         'FA_V=FA_R6 and FA_R6:GetFrameStrata() or "noref"', "碎片2(regular) strata"),
        ('FA_V=FA_R6 and FA_R6:GetFrameLevel() or -1', "碎片2(regular) level"),
        ('local x,y=FA_R3:GetCenter() FA_V=math.floor(x*10)/10', "fire center x"),
        ('local x,y=FA_R3:GetCenter() FA_V=math.floor(y*10)/10', "fire center y"),
        ('local x,y=FA_R6:GetCenter() FA_V=math.floor(x*10)/10', "碎片2 center x"),
        ('local x,y=FA_R6:GetCenter() FA_V=math.floor(y*10)/10', "碎片2 center y"),
        ('FA_V=FA_R3 and FA_R3:GetEffectiveScale() or -1', "fire scale"),
    ]
    for i, (expr, label) in enumerate(probes, 1):
        paste_cmd(pid, "/script " + expr)
        print(f"  [{i:02d}] {label:24s} = {read(pid, 'FA_V')!r}")
    paste_cmd(pid, "/script FA_R3=nil FA_R6=nil FA_V=nil")
    return 0


if __name__ == "__main__":
    sys.exit(main())
