# -*- coding: utf-8 -*-
"""fa_innerfire_apply.py — 在游戏内原地修复 FA「心灵之火」显示问题（2026-12-15）。

为什么不用 4600 字节的导入串：
  1) WoW 聊天框单行 ≤255 字符，且中文无法用 SendInput 直打；
  2) WeakAuras.Import 打开 UpdateFrame 后仍需手动点 Import 按钮。
  因此改为最小改动：只动两处 —— root.limit 与 心灵之火 子项的 triggers。

改动（可回滚，原始配置保存在 .longtask/tmp/fa_innerfire_compare/aura1.json）：
  A) WeakAuras.GetData("buff").limit = 12（原 1，12 子项互抢唯一显示格）
  B) 心灵之火 子项 triggers 换成干净 Aura(Modern) 触发器：
       type=secretAura, unit=player, debuffType=HELPFUL,
       secretShowOn=showOnMissing, event=Health,
       auraRankSpellIDs={"心灵之火"}（FA 按名字展开全部 rank/自定义 ID → 兜住 7128/602）
  其余子项（含 耐力 2 的串位）不动。

通道：剪贴板 + Ctrl+V → /script 执行（聊天命令用 /script，与 _flash_chatrun3.py 一致）。
验证：tools/pbread.GlobalReader 直接读回全局变量值，逐条断言，失败即中止。
用法：python -X utf8 tools/fa_innerfire_apply.py [pid]
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import send_key  # noqa: E402
import wininput  # noqa: E402
from pbread import GlobalReader  # noqa: E402

# 中文字符 → Lua \ddd 十进制字节转义（Lua 支持 \ddd，UTF-8 字节流逐字节转义）
def lua_cn(s: str) -> str:
    return "".join(f"\\{b}" for b in s.encode("utf-8"))


CN_FIRE = lua_cn("心灵之火")
FIRE = f'"{CN_FIRE}"'

STEPS: list[tuple[str, str | None, str | None]] = [
    # (lua line, verify key, expected value or None=不验证)
    ("FA_P=1", "FA_P", 1),
    ('FA_P=WeakAuras.GetData("buff") and 1 or 0', "FA_P", 1),
    (f'FA_P=WeakAuras.GetData({FIRE}) and 1 or 0', "FA_P", 1),
    ('WeakAuras.GetData("buff").limit=12 WeakAuras.Add(WeakAuras.GetData("buff"))', None, None),
    (f"FA_C=WeakAuras.GetData({FIRE})", None, None),
    ('FA_C.triggers={{trigger={type="secretAura",unit="player",debuffType="HELPFUL",'
     'secretShowOn="showOnMissing",auraTracking="native",event="Health"},'
     'untrigger={}},activeTriggerMode=1}', None, None),
    (f'local t=FA_C.triggers[1].trigger t.auraRankSpellIDs={{{FIRE}}} '
     't.secretUseRankSpellIDs=true t.secretUseSpellIDs=false t.useExactSpellId=true '
     'WeakAuras.Add(FA_C)', None, None),
    ('FA_V=WeakAuras.GetData("buff").limit', "FA_V", 12),
    (f'FA_V2=WeakAuras.GetData({FIRE}).triggers[1].trigger.event', "FA_V2", "Health"),
    (f'FA_V3=WeakAuras.GetData({FIRE}).triggers[1].trigger.auraRankSpellIDs[1]', "FA_V3", "心灵之火"),
    ("FA_C=nil FA_P=nil FA_V=nil FA_V2=nil FA_V3=nil", None, None),
]


def wow_pid() -> int:
    if len(sys.argv) > 1:
        return int(sys.argv[1])
    import psutil
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() == "wow.exe":
            return p.pid
    raise SystemExit("[fa_apply] 没找到 Wow.exe")


def set_clip(text: str) -> None:
    assert "'" not in text and "\n" not in text and text.isascii(), "只支持单行 ASCII（已转义）"
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"Set-Clipboard -Value '{text}'"],
        check=True, capture_output=True, timeout=15,
    )


def paste_cmd(pid: int, line: str) -> None:
    assert len(line) <= 255, f"超聊天框长度: {len(line)}"
    set_clip(line)
    hwnd = send_key.wins_of(pid)[0]
    send_key.focus(hwnd)
    send_key.press(0x0D)          # Enter 打开聊天框
    time.sleep(0.35)
    wininput.send_vk(0x11, True)  # Ctrl
    wininput.send_vk(0x56, True)  # V
    time.sleep(0.05)
    wininput.send_vk(0x56, False)
    wininput.send_vk(0x11, False)
    time.sleep(0.2)
    send_key.press(0x0D)          # Enter 执行
    time.sleep(0.45)


def read(pid: int, key: str):
    r = GlobalReader(pid)
    if not r.L:
        raise RuntimeError("Lua 主 VM 未定位")
    v = r.read_number(key)
    if v is None:
        v = r.read_string(key)
    return v


def main() -> int:
    pid = wow_pid()
    print(f"[fa_apply] Wow pid={pid}")
    for idx, (line, vkey, expected) in enumerate(STEPS, 1):
        lua = "/script " + line
        paste_cmd(pid, lua)
        if vkey is None:
            print(f"  [{idx}] 已发送（无验证）")
            continue
        got = read(pid, vkey)
        print(f"  [{idx}] {vkey} = {got!r}")
        if got != expected:
            print(f"[FAIL] 期望 {expected!r} 实得 {got!r}，中止（后续步骤未执行）")
            return 1
    print("[OK] 全部步骤完成并验证通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
