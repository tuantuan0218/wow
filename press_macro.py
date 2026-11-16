"""按宏键 v2 —— keybd_event 硬件事件版（2026-11-12）。

v1 用 pixelbridge.WoWKeys（PostMessageW），但 send_cmd.py 早已实证：
PostMessage 对本 DX 游戏常被忽略。战斗 hist 模式（震爆×4 连发）也证实
宏从未被真正执行。

v2 改用 keybd_event（系统输入队列，游戏无法区分，等同真人按键），
与 send_cmd.py /reload 实测可行的方式一致。

前提：
  · 插件已 /pbr on（默认开启）
  · 宏 PBRNEXT 已在动作条槽位 78（已由 PickupMacro+PlaceAction 程序化放置）
  · 槽位 78 绑定按键 0（bindings-cache.wtf 已确认）

用法：
  python press_macro.py                # 前台按键循环，1.4s GCD 间隔
  python press_macro.py --gap 1.4 --secs 0
"""
from __future__ import annotations

import argparse
import ctypes
import sys
import time

user32 = ctypes.windll.user32

VK = {
    "0": 0x30, "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34,
    "5": 0x35, "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39,
    "a": 0x41, "b": 0x42, "c": 0x43, "d": 0x44, "e": 0x45, "f": 0x46,
    "g": 0x47, "h": 0x48, "i": 0x49, "j": 0x4A, "k": 0x4B, "l": 0x4C,
    "m": 0x4D, "n": 0x4E, "o": 0x4F, "p": 0x50, "q": 0x51, "r": 0x52,
    "s": 0x53, "t": 0x54, "u": 0x55, "v": 0x56, "w": 0x57, "x": 0x58,
    "y": 0x59, "z": 0x5A,
}
VK_ESCAPE = 0x1B
KEYEVENTF_KEYUP = 0x0002
WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")


def find_wow():
    for cls in WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            return h
    return None


def focus(hwnd):
    """置前游戏窗口，保持最大化（不动窗口布局）。"""
    SW_MAXIMIZE = 3
    user32.ShowWindow(hwnd, SW_MAXIMIZE)
    time.sleep(0.25)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.2)
    user32.BringWindowToTop(hwnd)
    time.sleep(0.35)


def tap(vk):
    scan = user32.MapVirtualKeyW(vk, 0)
    user32.keybd_event(vk, scan, 0, 0)
    time.sleep(0.012)
    user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)
    time.sleep(0.020)


def foreground_is_wow(hwnd):
    """只在前台确为游戏窗口时才按键，避免抢焦点把按键打进别的程序。"""
    return user32.GetForegroundWindow() == hwnd


def main():
    ap = argparse.ArgumentParser(description="按宏键 v2（keybd_event 硬件事件）")
    ap.add_argument("--key", default="0", help="宏绑定的按键（默认 0）")
    ap.add_argument("--gap", type=float, default=1.4, help="按击间隔秒（GCD）")
    ap.add_argument("--secs", type=float, default=0, help="运行时长，0=一直跑")
    a = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    vk = VK.get(a.key.lower())
    if vk is None:
        print(f"[FAIL] 未知按键: {a.key}")
        return

    hwnd = find_wow()
    if not hwnd:
        print("[FAIL] 找不到游戏窗口")
        return
    print(f"[*] 游戏窗口 hwnd=0x{hwnd:X}", flush=True)
    focus(hwnd)

    # 先发一次 ESC：确保聊天框关闭， keystroke 不会打进聊天输入
    tap(VK_ESCAPE)
    time.sleep(0.3)

    print(f"[*] 按宏键 '{a.key}' (VK 0x{vk:X})，间隔 {a.gap}s")
    print("[*] Ctrl+C 停止\n")

    t0 = time.time()
    n = 0
    last = -1e18
    try:
        while True:
            now = time.time() - t0
            if a.secs > 0 and now > a.secs:
                break
            if now - last >= a.gap:
                if not foreground_is_wow(hwnd):
                    time.sleep(0.3)
                    continue  # 前台不是游戏：跳过本轮，不按键
                last = now
                tap(vk)
                n += 1
                if n % 10 == 1:
                    print(f"  {now:7.1f}s  已按 {n} 次", flush=True)
            time.sleep(0.02)
    except KeyboardInterrupt:
        print("\n[*] 已停止")
    print(f"\n[*] 共按 {n} 次")


if __name__ == "__main__":
    main()
