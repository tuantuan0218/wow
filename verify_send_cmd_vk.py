"""verify_send_cmd_vk.py — 校验 send_cmd.py 的 VK 表能否完整输入给定载荷。
用法: python verify_send_cmd_vk.py "/run C_ChatInfo.SendChatMessage({text=\"x\"})"
无参时用默认载荷（§7 步骤 3）。
"""
import re
import sys

SRC = r"D:\tdsh\wow\send_cmd.py"
DEFAULT = '/run C_ChatInfo.SendChatMessage({text="PBS c1 t0", chatType="SAY"})'

payload = sys.argv[1] if len(sys.argv) > 1 else DEFAULT

src = open(SRC, encoding="utf-8").read()
ns = {}
for pat in (r"VK = \{.*?\n\}", r"SHIFT_CHARS = set\([^\n]*\)",
            r"SHIFT_CHARS\.update\([^\n]*\)"):
    m = re.search(pat, src, re.S)
    if m:
        exec(m.group(0), ns)

VK = ns["VK"]
missing = sorted({c for c in payload if c.lower() not in VK})
print("payload :", payload)
print("missing :", missing if missing else "[]  -> 可完整输入")
sys.exit(1 if missing else 0)
