# -*- coding: utf-8 -*-
"""解析 PBProbeGoal SV（v1.2.1，b:1 归一格式）——槽位表 + 名字 + 特定 ID。"""
import sys
sys.path.insert(0, r"D:\tdsh\wow\tools")
from probe_cd_parse import Parser
from pathlib import Path

sv = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
          r"\SavedVariables\PBProbeGoal.lua")
text = sv.read_text(encoding="utf-8", errors="replace")
db = Parser(text[text.index("{"):]).parse()

print(f"build={db.get('build')}  buildAt={db.get('buildAt')}")

print("\n=== follow ===")
print(db.get("follow"))

print("\n=== names ===")
names = db.get("names") or {}
for i, e in (names.items() if isinstance(names, dict) else enumerate(names)):
    if isinstance(e, dict):
        print(f"  [{i}] exists={e.get('exists')} name={e.get('name')!r} "
              f"idSecret={e.get('idSecret')}")

print("\n=== scans ===")
scans = db.get("scans") or {}
for i, s in (scans.items() if isinstance(scans, dict) else enumerate(scans)):
    if not isinstance(s, dict):
        continue
    rows = s.get("rows") or {}
    print(f"扫描段[{i}] tag={s.get('tag')} ms={s.get('ms')} "
          f"gcdSecret={s.get('gcdSecret')} swdSlot={s.get('swdSlot')}")
    n = 0
    for r in (rows.values() if isinstance(rows, dict) else rows):
        if not isinstance(r, dict) or r.get("has") != "b:1":
            continue
        n += 1
        if n <= 70:
            line = f"  槽{r.get('slot'):>3}: info={r.get('info')}"
            if "acd" in r:
                line += f" acd={r.get('acd')}"
            if "sp_cd" in r:
                line += f" sp_cd={r.get('sp_cd')}"
            if "sp_rem" in r:
                line += f" sp_rem={r.get('sp_rem')}"
            print(line)
    print(f"  活槽总数: {n}")
    sp = s.get("special") or {}
    for k, v in (sp.items() if isinstance(sp, dict) else enumerate(sp)):
        if isinstance(v, dict):
            print(f"    ID {v.get('id')}: cd={v.get('p_cd')} dobj={v.get('p_dobj')} "
                  f"rem={v.get('p_rem')} dz={v.get('p_dz')}")

print("\n=== mid（战斗中采样）===")
mid = db.get("mid") or {}
ml = list(mid.values()) if isinstance(mid, dict) else mid
print(f"{len(ml)} 份")
for m in ml[:10]:
    if isinstance(m, dict):
        print(f"  t={m.get('t')} actives={m.get('actives')} "
              f"swd={m.get('swd')} gcd589={m.get('gcd589')}")
