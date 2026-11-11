"""用硬件事件（keybd_event）向游戏发送聊天命令。

为什么用硬件事件：PostMessage 对 DX 游戏常被忽略（之前实测命令发不进游戏）。
keybd_event 走系统输入队列，游戏无法区分，等同真人按键。

用法：
    python send_cmd.py "/reload"
    python send_cmd.py "/pbr on"
"""
from __future__ import annotations

import ctypes
import sys
import time

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")


def find_wow():
    for cls in WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            return h
    return None


def focus(hwnd):
    """把游戏窗口置于前台，**不改变窗口尺寸/位置**。

    用户要求："不要动我的窗口 就最大化"。
    之前用 SW_RESTORE(9) 会把最大化还原成普通窗口，已改为：
      · 保持最大化 → 只在非最大化时才最大化
      · 绝不调用 SW_RESTORE
    """
    SW_MAXIMIZE = 3
    # 实测：只调 SetForegroundWindow 时输入不会被转发到游戏，
    # 必须配合 ShowWindow 激活。用 SW_MAXIMIZE 保证窗口保持最大化
    # （绝不使用 SW_RESTORE，那会把最大化还原）。
    user32.ShowWindow(hwnd, SW_MAXIMIZE)
    time.sleep(0.25)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.2)
    user32.BringWindowToTop(hwnd)
    time.sleep(0.35)


# 虚拟键码表（覆盖命令需要的字符）
VK = {
    "/": 0xBF, "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34, "5": 0x35,
    "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39, "0": 0x30,
    "a": 0x41, "b": 0x42, "c": 0x43, "d": 0x44, "e": 0x45, "f": 0x46,
    "g": 0x47, "h": 0x48, "i": 0x49, "j": 0x4A, "k": 0x4B, "l": 0x4C,
    "m": 0x4D, "n": 0x4E, "o": 0x4F, "p": 0x50, "q": 0x51, "r": 0x52,
    "s": 0x53, "t": 0x54, "u": 0x55, "v": 0x56, "w": 0x57, "x": 0x58,
    "y": 0x59, "z": 0x5A, " ": 0x20, "-": 0xBD, "_": 0xBD,
}
VK_RETURN = 0x0D
VK_ESCAPE = 0x1B
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001


def tap(vk, extended=False):
    flags = KEYEVENTF_EXTENDEDKEY if extended else 0
    user32.keybd_event(vk, 0, flags, 0)
    time.sleep(0.012)
    user32.keybd_event(vk, 0, flags | KEYEVENTF_KEYUP, 0)
    time.sleep(0.020)


def type_text(text):
    for ch in text:
        low = ch.lower()
        if low in VK:
            shift = ch.isupper()
            if shift:
                user32.keybd_event(0x10, 0, 0, 0)      # Shift down
            tap(VK[low])
            if shift:
                user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)
        else:
            print(f"  [跳过] 无键码: {ch!r}", file=sys.stderr)


def send_command(cmd: str):
    hwnd = find_wow()
    if not hwnd:
        print("[FAIL] 找不到游戏窗口")
        return False
    focus(hwnd)

    # 先按两次 ESC：清除可能已打开的聊天框/对话框/菜单，
    # 否则后面的 RETURN 会变成"关闭"而不是"打开聊天"
    tap(VK_ESCAPE)
    time.sleep(0.12)
    tap(VK_ESCAPE)
    time.sleep(0.25)

    # 打开聊天框（回车）
    tap(VK_RETURN)
    time.sleep(0.25)
    # 输入命令
    type_text(cmd)
    time.sleep(0.15)
    # 回车送出
    tap(VK_RETURN)
    time.sleep(0.20)
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python send_cmd.py \"/reload\"")
        sys.exit(1)
    cmd = sys.argv[1]
    print(f"[*] 发送: {cmd}")
    ok = send_command(cmd)
    print("[OK] 已发送" if ok else "[FAIL]")
