# -*- coding: utf-8 -*-
"""ah_interact.py — 单键硬件投递器（keybd_event，前台校验，绝不抢焦点）。

背景：PostMessage 对本 DX 游戏常被忽略（send_cmd.py / press_macro.py 均已实证
宏/命令从未真正生效）。keybd_event 走系统输入队列，游戏无法区分，等同真人按键。

配方（同 send_cmd.tap / press_macro.tap）：
  scan = MapVirtualKeyW(vk, 0)          # MAPVK_VK_TO_VSC，补扫描码
  keybd_event(vk, scan, flags, 0)       # 按下（EXTENDEDKEY 按需）
  keybd_event(vk, scan, flags|KEYEVENTF_KEYUP, 0)   # 抬起

纪律：
  · 前台校验：Wow 不在前台 → exit 2，绝不抢焦点/激活窗口。
  · 单次按下+抬起，不重试（防重复开窗/误触）。
  · 绝无购买 API（AST 自检，banned 集同 ah_session._no_purchase_commands）。

用法：
    python tools/ah_interact.py [--key F8] [--dry-run]
退出码：0 已发送 / 2 非前台 / 3 无 Wow 窗口 / 4 发送失败；--dry-run 零副作用 rc=0。
日志：.longtask/tmp/ah_interact_YYYYmmdd-HHMMSS.log（--dry-run 不落日志）。
"""
from __future__ import annotations

import argparse
import ctypes
import datetime
import sys
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))

LOGDIR = REPO / ".longtask" / "tmp"

_WOW_CLASSES = ("GxWindowClass", "waApplication Window", "GxWindowClassD3d")

user32 = ctypes.windll.user32
user32.MapVirtualKeyW.argtypes = [ctypes.c_uint, ctypes.c_uint]
user32.MapVirtualKeyW.restype = ctypes.c_uint
user32.GetForegroundWindow.restype = ctypes.c_void_p

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001

VK_F = {f"F{i}": 0x70 + i - 1 for i in range(1, 13)}
VK_KEYS: dict[str, int] = {
    **{ch: ord(ch) for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
    **VK_F,
    "ESCAPE": 0x1B, "ESC": 0x1B, "SPACE": 0x20, "TAB": 0x09,
    "NUMPADDECIMAL": 0x6E, "DECIMAL": 0x6E, "NUMPAD0": 0x60,
    "NUMPADENTER": 0x0D,
    "`": 0xC0, "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, "\\": 0xDC,
    ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF,
}
VK_MODIFIERS = {"SHIFT": 0x10, "CTRL": 0x11, "CONTROL": 0x11, "ALT": 0x12}
# 需带 EXTENDEDKEY 标志的键（方向键/Ins/Del 等右侧小键盘区；F1-F12 与字母不需要）
VK_EXTENDED = {0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x23, 0x24}


class KeyParseError(ValueError):
    """键名无法解析。"""


def parse_key(name: str) -> tuple[list[int], int]:
    """'SHIFT-F8' → ([VK_SHIFT], VK_F8)。修饰前缀可叠加（SHIFT-CTRL-F2）。
    非法键抛 KeyParseError。"""
    parts = [p.strip().upper() for p in str(name).split("-")]
    if not parts or not all(parts):
        raise KeyParseError(f"空键名: {name!r}")
    mods: list[int] = []
    for p in parts[:-1]:
        if p not in VK_MODIFIERS:
            raise KeyParseError(f"未知修饰键: {p!r}（支持 SHIFT/CTRL/ALT）")
        mods.append(VK_MODIFIERS[p])
    main = parts[-1]
    if main not in VK_KEYS:
        raise KeyParseError(
            f"未知主键: {main!r}（支持 F1-F12/字母/数字/常用符号/NUMPADDECIMAL 等）")
    return mods, VK_KEYS[main]


def find_wow_hwnd() -> int | None:
    """按窗口类找 Wow 主窗口（同 ah_session._WOW_CLASSES），找不到返回 None。"""
    for cls in _WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            return h
    return None


def foreground_is_wow(hwnd: int) -> bool:
    """只在前台确为游戏窗口时才按键，避免把按键打进别的程序。"""
    return user32.GetForegroundWindow() == hwnd


def send_key(mods: list[int], vk: int, _user32=None) -> bool:
    """keybd_event 修饰键按下 → 主键按下+抬起 → 修饰键抬起（倒序）。
    单次，不重试。_user32 供自测 mock（默认真 user32）。
    返回 False 表示底层调用抛异常（发送失败 → 调用方 exit 4）。"""
    u = _user32 if _user32 is not None else user32
    try:
        scan = u.MapVirtualKeyW(vk, 0)  # MAPVK_VK_TO_VSC
        flags = KEYEVENTF_EXTENDEDKEY if vk in VK_EXTENDED else 0
        for m in mods:
            u.keybd_event(m, u.MapVirtualKeyW(m, 0), 0, 0)
        u.keybd_event(vk, scan, flags, 0)
        u.keybd_event(vk, scan, flags | KEYEVENTF_KEYUP, 0)
        for m in reversed(mods):
            u.keybd_event(m, u.MapVirtualKeyW(m, 0), KEYEVENTF_KEYUP, 0)
        return True
    except Exception:
        return False


def run(key: str, log=None, _user32=None) -> int:
    """真跑主路径：找窗口 → 前台校验 → 发键 → 落日志。→ 0/2/3/4。
    _user32 供自测 mock（默认真 user32）。"""
    u = _user32 if _user32 is not None else user32
    def say(msg: str):
        print(f"[{datetime.datetime.now():%H:%M:%S}] {msg}", flush=True)
        if log:
            log(msg)

    try:
        mods, vk = parse_key(key)
    except KeyParseError as e:
        say(f"FAIL 键名解析：{e}")
        return 4
    hwnd = None
    for cls in _WOW_CLASSES:
        hwnd = u.FindWindowW(cls, None)
        if hwnd:
            break
    if not hwnd:
        say("FAIL：Wow 窗口未找到（GxWindowClass 等三类全无）——安全退出")
        return 3
    if u.GetForegroundWindow() != hwnd:
        say("FAIL：Wow 不在前台（纪律：绝不抢焦点）——安全退出，请把游戏切到前台")
        return 2
    ok = send_key(mods, vk, _user32=u)
    if ok:
        say(f"OK：已发送键 {key!r}（vk=0x{vk:02X} mods={[hex(m) for m in mods]}，单次不重试）")
        return 0
    say("FAIL：keybd_event 发送失败")
    return 4


def dry_run(key: str) -> int:
    """零副作用：打印将做什么，不找窗口、不发键、不落日志。rc=0。"""
    try:
        mods, vk = parse_key(key)
        seq = ([hex(m) for m in mods] + [hex(vk)])
        print(f"[DRY] 将解析键 {key!r} → 修饰 {[hex(m) for m in mods]} 主键 vk=0x{vk:02X}")
        print(f"[DRY] 将按序 keybd_event：修饰 down={[hex(m) for m in mods]} → "
              f"主键 down/up vk=0x{vk:02X}（含 MapVirtualKeyW 扫描码）→ 修饰 up 倒序；"
              f"单次，不重试")
    except KeyParseError as e:
        print(f"[DRY] 键名 {key!r} 无法解析：{e}（真跑将 exit 4）")
        return 0
    print("[DRY] 将找 Wow 窗口（GxWindowClass/waApplication Window/GxWindowClassD3d）；"
          "找不到 → exit 3")
    print("[DRY] 将校验 Wow 在前台；不在前台 → exit 2，绝不抢焦点")
    print(f"[DRY] 将落日志 {LOGDIR / 'ah_interact_YYYYmmdd-HHMMSS.log'}（本次不落）")
    print("[DRY] 零副作用完成，rc=0")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="单键硬件投递器（keybd_event，前台校验）")
    ap.add_argument("--key", default="F8", help="键名，支持 F1-F12/字母/数字，"
                    "前缀 SHIFT-/CTRL-/ALT-（默认 F8）")
    ap.add_argument("--dry-run", action="store_true",
                    help="零副作用：打印将做什么，不找窗口不发键不落日志")
    args = ap.parse_args(argv)
    if args.dry_run:
        return dry_run(args.key)
    log_lines: list[str] = []
    rc = run(args.key, log_lines.append)
    path = LOGDIR / f"ah_interact_{datetime.datetime.now():%Y%m%d-%H%M%S}.log"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
        print(f"[日志] {path}")
    except Exception as e:  # noqa: BLE001 — 日志失败不影响退出码语义
        print(f"[WARN] 日志落盘失败：{e}")
    return rc


def _no_purchase_commands() -> bool:
    """源码自检：AST 标识符不得出现购买 API 名（banned 集同 ah_session）。"""
    import ast as _ast
    banned = {"PlaceBid", "ConfirmCommoditiesPurchase", "StartCommoditiesPurchase",
              "PlaceAuctionBid", "SendSearchQuery", "SendBrowseQuery"}
    try:
        tree = _ast.parse(Path(__file__).read_text(encoding="utf-8"))
    except SyntaxError:
        return False
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Attribute) and node.attr in banned:
            return False
        if isinstance(node, _ast.Name) and node.id in banned:
            return False
        if isinstance(node, _ast.Call) and getattr(node.func, "id", "") in banned:
            return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())
