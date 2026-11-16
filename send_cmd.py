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

    # 某些客户端窗口类为 #32770，只能按可见标题回退匹配。
    result = 0

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def enum_proc(hwnd, _lparam):
        nonlocal result
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length != len("World of Warcraft"):
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if buf.value == "World of Warcraft":
            result = hwnd
            return False
        return True

    user32.EnumWindows(enum_proc, 0)
    if result:
        return result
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
    "(": 0x39, ")": 0x30, ";": 0xBA, "=": 0xBB, ".": 0xBE, ",": 0xBC,
    "'": 0xDE, '"': 0xDE, ":": 0xBA, "?": 0xBF, "!": 0x31, "+": 0xBB, "*": 0x37,
    "|": 0xDC, "{": 0xDB, "}": 0xDD,   # OEM_5/OEM_4/OEM_6, 均需 Shift（SHIFT_CHARS 已含）
}
# 需要 Shift 的符号
SHIFT_CHARS = set("_(){}<>!@#%^&*+?:\"~|'")
# 上面未覆盖的补充：= ; ' . , 都需要 Shift
SHIFT_CHARS.update("=;'.:")
VK_RETURN = 0x0D
VK_ESCAPE = 0x1B
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001


def tap(vk, extended=False):
    flags = KEYEVENTF_EXTENDEDKEY if extended else 0
    scan = user32.MapVirtualKeyW(vk, 0)  # MAPVK_VK_TO_VSC：补扫描码，空格等键必需
    user32.keybd_event(vk, scan, flags, 0)
    time.sleep(0.012)
    user32.keybd_event(vk, scan, flags | KEYEVENTF_KEYUP, 0)
    time.sleep(0.020)


def type_text(text):
    """返回被跳过的字符数。>0 表示命令被静默截断，调用方不得报成功。"""
    skipped = 0
    for ch in text:
        low = ch.lower()
        if low in VK:
            shift = ch.isupper() or ch in SHIFT_CHARS
            if shift:
                user32.keybd_event(0x10, 0, 0, 0)      # Shift down
            tap(VK[low])
            if shift:
                user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)
        else:
            skipped += 1
            print(f"  [跳过] 无键码: {ch!r}", file=sys.stderr)

    return skipped

VK_CONTROL = 0x11
VK_V = 0x56

def ctrl_v():
    """粘贴剪贴板：中文命令字符无键码，走 Ctrl+V（聊天框支持粘贴）。"""
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    time.sleep(0.03)
    tap(VK_V)
    time.sleep(0.03)
    user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.10)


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
    parts = cmd.split("{clip}")
    skipped = 0
    for i, part in enumerate(parts):
        if i > 0:
            ctrl_v()
        skipped += type_text(part)
    time.sleep(0.15)
    # 回车送出
    tap(VK_RETURN)
    time.sleep(0.20)
    if skipped > 0:
        print(f"[FAIL] 有 {skipped} 个字符无键码被丢弃，命令已被截断，未可靠送达", file=sys.stderr)
        return False
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python send_cmd.py \"/reload\"")
        sys.exit(1)
    cmd = sys.argv[1]
    print(f"[*] 发送: {cmd}")
    ok = send_command(cmd)
    print("[OK] 已发送" if ok else "[FAIL]")
