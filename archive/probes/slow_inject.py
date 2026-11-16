# -*- coding: utf-8 -*-
"""slow_inject.py — 前台检查 + 慢速键入注入（60ms/键，对抗 Shift 丢失）
用法: python slow_inject.py "/run ..." [--check-only]
"""
import ctypes, ctypes.wintypes as wt, time, sys

user32 = ctypes.windll.user32
WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")

def find_wow():
    for cls in WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h: return h
    return None

hwnd = find_wow()
if not hwnd:
    print("[FAIL] 找不到游戏窗口"); sys.exit(1)

fg = user32.GetForegroundWindow()
fg_is_wow = (fg == hwnd)
print(f"game-hwnd={hwnd}  foreground={fg}  game-is-foreground={fg_is_wow}")

if "--check-only" in sys.argv:
    sys.exit(0 if fg_is_wow else 2)

if not fg_is_wow:
    print("[SKIP] 游戏不在前台——按键会打到别的窗口，不注入")
    sys.exit(2)

# 前台就是游戏 → 安全注入（慢速）
VK = {
    "/": 0xBF, "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34, "5": 0x35,
    "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39, "0": 0x30,
    "a": 0x41, "b": 0x42, "c": 0x43, "d": 0x44, "e": 0x45, "f": 0x46,
    "g": 0x47, "h": 0x48, "i": 0x49, "j": 0x4A, "k": 0x4B, "l": 0x4C,
    "m": 0x4D, "n": 0x4E, "o": 0x4F, "p": 0x50, "q": 0x51, "r": 0x52,
    "s": 0x53, "t": 0x54, "u": 0x55, "v": 0x56, "w": 0x57, "x": 0x58,
    "y": 0x59, "z": 0x5A, " ": 0x20, "-": 0xBD, "_": 0xBD,
    "(": 0x39, ")": 0x30, ";": 0xBA, "=": 0xBB, ".": 0xBE, ",": 0xBC,
    "'": 0xDE, '"': 0xDE, ":": 0xBA, "?": 0xBF, "!": 0x31, "+": 0xBB, "*": 0x37,
    "|": 0xDC, "{": 0xDB, "}": 0xDD,
}
SHIFT_CHARS = set("_(){}<>!@#%^&*+?:\"~|'")
SHIFT_CHARS.update("=;'.:")
KEYEVENTF_KEYUP = 0x0002

def tap(vk):
    scan = user32.MapVirtualKeyW(vk, 0)
    user32.keybd_event(vk, scan, 0, 0)
    time.sleep(0.03)
    user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)
    time.sleep(0.05)

cmd = next(a for a in sys.argv[1:] if not a.startswith("--"))
# 聚焦（游戏已前台则无副作用）
user32.SetForegroundWindow(hwnd)
time.sleep(0.2)
# ESC x2 清态
tap(0x1B); tap(0x1B)
# 开聊天
tap(0x0D)
time.sleep(0.3)
# 慢速键入 60ms/键
skipped = 0
for ch in cmd:
    low = ch.lower()
    if low in VK:
        shift = ch.isupper() or ch in SHIFT_CHARS
        if shift:
            user32.keybd_event(0x10, 0, 0, 0)
            time.sleep(0.03)
        tap(VK[low])
        if shift:
            time.sleep(0.03)
            user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.03)  # 额外间隔 → 总 ~60-90ms/键
    else:
        skipped += 1
time.sleep(0.2)
# 发送
tap(0x0D)
print(f"[OK] slow-injected ({skipped} skipped)")
