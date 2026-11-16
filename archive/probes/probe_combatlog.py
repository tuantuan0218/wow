r"""probe_combatlog.py — 验证 LoggingCombat / WoWCombatLog 通道（§2-②F 与 §2-②G 的证据来源）。

用法: I:\Python314\python.exe -X utf8 probe_combatlog.py
"""
import re

EXE = r"D:\World of Warcraft\_forever_\Wow.exe"
d = open(EXE, "rb").read()

print("=== 1. LoggingCombat / LoggingChat 在全局函数注册表的位置 ===")
for m in re.finditer(rb"LoggingCombat", d):
    s = max(0, m.start() - 500)
    e = min(len(d), m.end() + 500)
    print(f"--- @0x{m.start():08x} ---")
    print("".join(chr(b) if 32 <= b < 127 else "." for b in d[s:e]))
    print()

print("=== 2. 写入目标字符串簇（Logs\\WoWCombatLog*.txt）===")
i = d.find(b"Logs\\WoWCombatLog.txt")
if i > 0:
    s = max(0, i - 260)
    e = min(len(d), i + 260)
    print(f"--- @0x{i:08x} ---")
    print("".join(chr(b) if 32 <= b < 127 else "." for b in d[s:e]))
else:
    print("  NOT FOUND")

print()
print("=== 3. combatLogUniqueFilename CVar ===")
j = d.find(b"combatLogUniqueFilename")
if j > 0:
    print(f"--- @0x{j:08x} ---")
    print("".join(chr(b) if 32 <= b < 127 else "." for b in d[max(0, j - 200):j + 260]))

print()
print("=== 4. C_CombatLog / C_CombatLogSecure Usage 文档 ===")
for m in re.finditer(rb"Usage: [^\x00]{0,150}", d):
    t = m.group(0).decode("latin1")
    if "C_CombatLog" in t:
        print(f"  @0x{m.start():08x} {t}")

print()
print("=== 5. 关键符号计数 ===")
for n in (b"LoggingCombat", b"LoggingChat", b"IsLoggingCombat",
          b"C_CombatLogSecure", b"IsCombatLogRestricted",
          b"C_CombatLog.GetEntryCount", b"CombatLogEntry::PushEvent"):
    print(f"  {n.decode():34s} {d.count(n)}")
