# -*- coding: utf-8 -*-
"""analyze_combatlog.py — ②F 判定：CLEU 明文 vs secret 掩码
用法: python analyze_combatlog.py [日志路径]
"""
import io, re, sys, glob, os

# 找最新的 combat log
if len(sys.argv) > 1:
    path = sys.argv[1]
else:
    cands = glob.glob(r"D:\World of Warcraft\_forever_\Logs\WoWCombatLog*.txt")
    if not cands:
        print("NO_FILE"); sys.exit(1)
    path = max(cands, key=os.path.getmtime)

size = os.path.getsize(path)
print(f"file: {path}")
print(f"size: {size} B")

if size == 0:
    print("EMPTY — 尚无战斗事件写入")
    sys.exit(0)

with io.open(path, "r", encoding="utf-8", errors="replace") as f:
    lines = f.read().splitlines()

print(f"lines: {len(lines)}")
print()
print("=== 前 8 行原文 ===")
for l in lines[:8]:
    print("  " + l[:200])
print()

# 分类统计
plaintext_spell = len([l for l in lines if re.search(r"暗言术|噬灵瘟疫|吸血鬼之拥|心灵震爆|精神鞭笞|真言术", l)])
guid = len([l for l in lines if re.search(r"Player-|Creature-0", l)])
masked = len([l for l in lines if re.search(r"\*\*\*|\"\\*\\*|Unknown", l)])
events = {}
for l in lines:
    m = re.search(r"(SPELL_[A-Z_]+|SWING_[A-Z_]+|DAMAGE_[A-Z_]+|UNIT_DIED|ENVIRONMENTAL_[A-Z_]+)", l)
    if m: events[m.group(1)] = events.get(m.group(1), 0) + 1

print("=== 判定统计 ===")
print(f"  含中文法术名(明文): {plaintext_spell}")
print(f"  含 GUID:            {guid}")
print(f"  含掩码/Unknown:     {masked}")
print(f"  事件类型: {sorted(events.items(), key=lambda x:-x[1])[:10]}")
print()
if plaintext_spell > 0 and guid > 0:
    print("VERDICT: ②F 明文落盘 —— 完整外部通道成立（法术名/GUID 可读，secret 未污染文件）")
elif len(lines) > 0:
    print("VERDICT: ②F 有事件但需人工判读明文比例（见上方原文）")
