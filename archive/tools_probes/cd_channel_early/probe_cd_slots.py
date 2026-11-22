# -*- coding: utf-8 -*-
"""解析扫描 rows：列出全部活槽的 info/acd/spell CD（正确处理 b:true）。"""
import sys
sys.path.insert(0, r"D:\tdsh\wow\tools")
from probe_cd_parse import Parser
from pathlib import Path

text = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
            r"\SavedVariables\PBProbeCD.lua").read_text(
    encoding="utf-8", errors="replace")
db = Parser(text[text.index("{"):]).parse()

scans = db.get("scans") or {}
for i, s in (scans.items() if isinstance(scans, dict) else enumerate(scans)):
    if not isinstance(s, dict):
        continue
    rows = s.get("rows") or {}
    print(f"扫描段[{i}] tag={s.get('tag')} ms={s.get('ms')} "
          f"gcdSecret={s.get('gcdSecret')} swdSlot={s.get('swdSlot')}")
    n = 0
    for r in (rows.values() if isinstance(rows, dict) else rows):
        if not isinstance(r, dict) or r.get("has") not in ("b:1", "b:true"):
            continue
        n += 1
        line = f"  槽{r.get('slot'):>3}: info={r.get('info')}"
        if "sp_cd" in r:
            line += f"  sp_cd={r.get('sp_cd')}"
        if "sp_rem" in r:
            line += f" sp_rem={r.get('sp_rem')}"
        if "acdSecret" in r:
            line += f" acdSecret={r.get('acdSecret')}"
        print(line)
    print(f"  活槽总数: {n}\n")
