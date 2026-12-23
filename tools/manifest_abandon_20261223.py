#!/usr/bin/env python3
"""manifest_abandon_20261223.py — owner 12-23 深夜定案：260626 放弃。
J:\AirBackup\MANIFEST.md 的 260626 行从「待重建」改为「放弃」，待办段同步。
"""
import sys

P = r"J:\AirBackup\MANIFEST.md"
s = open(P, encoding="utf-8").read()
n = 0

old = "✗ 12-22 04:33 误删，待重建 |"
new = "✗ owner 12-23 深夜定案放弃（不再追明文重建） |"
if old in s:
    s = s.replace(old, new); n += 1

old2 = "- 260626 闭环条件：明文到位 → D:\\tdsh\\wow\\tools\\carve_stitch8_auto_260626.py 重建 → sha256=6a26d344… 复验 → 移回 J:\\AirBackup\\260626.tar.gz → 更新本表。"
new2 = "- 260626 owner 已定案放弃（12-23 深夜口谕「不要了」）；J: 解除写入保护可正常使用；zk_partial 残件留档无碍。"
if old2 in s:
    s = s.replace(old2, new2); n += 1

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"MANIFEST_ABANDON_OK replaced={n}")
