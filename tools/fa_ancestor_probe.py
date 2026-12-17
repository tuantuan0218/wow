# -*- coding: utf-8 -*-
"""fa_ancestor_probe.py — 找出 心灵之火 region 隐藏的祖先层；对照普通触发器子项。"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from fa_innerfire_apply import paste_cmd, read, wow_pid  # noqa: E402


def main() -> int:
    pid = wow_pid()
    probes = [
        # 设置 FA_R3（fire）与 FA_R6（碎片2 普通触发器）
        ('local g=WeakAuras.GetData("buff") FA_R3=WeakAuras.GetRegion(g.controlledChildren[3]) '
         'FA_R6=WeakAuras.GetRegion(g.controlledChildren[6]) FA_V="ok"', "setup"),
        # 祖先链：parent / grandparent / great-grandparent
        ('FA_P1=FA_R3:GetParent() FA_V=FA_P1 and (FA_P1:IsVisible() and 1 or 0) or "nil"', "L1 parent visible"),
        ('FA_V=(FA_P1==WeakAuras.GetRegion("buff")) and 1 or 0', "L1 == group region"),
        ('FA_V=FA_P1 and (FA_P1:IsShown() and 1 or 0) or "nil"', "L1 IsShown"),
        ('FA_P2=FA_P1 and FA_P1:GetParent() FA_V=FA_P2 and (FA_P2:IsVisible() and 1 or 0) or "nil"',
         "L2 visible"),
        ('FA_V=(FA_P2==WeakAuras.GetRegion("buff")) and 1 or 0', "L2 == group region"),
        ('FA_P3=FA_P2 and FA_P2:GetParent() FA_V=FA_P3 and (FA_P3:IsVisible() and 1 or 0) or "nil"',
         "L3 visible"),
        ('FA_V=(FA_P3==WeakAuras.GetRegion("buff")) and 1 or 0', "L3 == group region"),
        # 对照：普通触发器子项 碎片2
        ('FA_V=FA_R6 and (FA_R6:IsVisible() and 1 or 0) or -1', "碎片2 IsVisible"),
        ('FA_V=FA_R6 and (FA_R6:IsShown() and 1 or 0) or -1', "碎片2 IsShown"),
        ('FA_V=FA_R6 and FA_R6:GetParent() and (FA_R6:GetParent():IsVisible() and 1 or 0) or -1',
         "碎片2 parent visible"),
        # 心火现在在不在身上（再确认一次）
        ('FA_V=(C_UnitAuras.GetPlayerAuraBySpellID(7128) or C_UnitAuras.GetPlayerAuraBySpellID(602) '
         'or C_UnitAuras.GetPlayerAuraBySpellID(588)) and 1 or 0', "inner fire present"),
    ]
    for i, (expr, label) in enumerate(probes, 1):
        paste_cmd(pid, "/script " + expr)
        print(f"  [{i:02d}] {label:24s} = {read(pid, 'FA_V')!r}")
    paste_cmd(pid, "/script FA_R3=nil FA_R6=nil FA_P1=nil FA_P2=nil FA_P3=nil FA_V=nil")
    return 0


if __name__ == "__main__":
    sys.exit(main())
