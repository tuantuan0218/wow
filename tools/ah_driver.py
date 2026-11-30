"""AH 交易驱动器：带前台硬校验的游戏命令通道。

铁律（2026-11-30 实测教训）：
  · keybd_event 按键打给"当前前台窗口"。游戏不在前台 = 命令泄进别的窗口
    （刚才 /dance 打进了用户的 Edge）。所以每个按键批次前必须
    验证 GetForegroundWindow() == wow_hwnd，失败绝不发键。
  · 抢前台用 SwitchToThisWindow(hwnd, True)（记忆实证可靠），
    SetForegroundWindow / AttachThreadInput 都会败。
  · 中文命令走剪贴板 Ctrl+V（聊天框支持粘贴）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# SwitchToThisWindow 在 user32 序号表里，无直接原型
user32.SwitchToThisWindow.argtypes = [ctypes.c_void_p, ctypes.c_bool]


def find_wow():
    for cls in ("GxWindowClass", "waApplication Window", "GxWindowClassD3d"):
        h = user32.FindWindowW(cls, None)
        if h:
            return h
    # 回退：按标题找（中文客户端标题为 魔兽世界 / World of Warcraft）
    for title in ("魔兽世界", "World of Warcraft"):
        h = user32.FindWindowW(None, title)
        if h:
            return h
    return None


def is_foreground(hwnd) -> bool:
    return user32.GetForegroundWindow() == hwnd


def focus_wow(hwnd, tries: int = 5) -> bool:
    """抢前台并验证；失败重试。绝不发键到非游戏窗口。"""
    for i in range(tries):
        user32.SwitchToThisWindow(hwnd, True)
        time.sleep(0.45)
        if is_foreground(hwnd):
            return True
        time.sleep(0.3 * (i + 1))
    return False


def ensure_focus(hwnd) -> bool:
    return is_foreground(hwnd) or focus_wow(hwnd)


VK_RETURN = 0x0D
VK_ESCAPE = 0x1B
VK_CONTROL = 0x11
VK_V = 0x56
KEYEVENTF_KEYUP = 0x0002


def tap(vk: int, delay: float = 0.03):
    user32.keybd_event(vk, 0, 0, 0)
    time.sleep(0.025)
    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(delay)


def set_clipboard(text: str):
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
        input=text.encode("utf-8"), capture_output=True,
    )


def send_command(cmd: str, hwnd=None) -> bool:
    """Enter 开聊天 → 粘贴 → Enter 发送。每步前后验证前台，丢焦点即中止。"""
    hwnd = hwnd or find_wow()
    if not hwnd:
        print("[FAIL] 找不到游戏窗口")
        return False
    if not ensure_focus(hwnd):
        print("[FAIL] 抢不到前台，拒绝发键")
        return False
    tap(VK_RETURN, 0.35)                      # 开聊天框
    if not is_foreground(hwnd):
        print("[ABORT] 开聊天后丢失前台，回退 ESC")
        tap(VK_ESCAPE, 0.2)
        return False
    set_clipboard(cmd)
    time.sleep(0.15)
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    tap(VK_V, 0.30)
    user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.15)
    if not is_foreground(hwnd):
        print("[ABORT] 粘贴后丢失前台，回退 ESC（命令未发送）")
        tap(VK_ESCAPE, 0.2)
        return False
    tap(VK_RETURN, 0.30)                      # 发送
    time.sleep(0.4)
    return True


# ---- 截屏 ----
gdi32 = ctypes.windll.gdi32


def shot_png(tag: str = "_ah") -> str:
    """PrintWindow 对当前全屏 D3D 返回黑帧 → 改屏幕 DC 抓窗口矩形。"""
    import os
    from PIL import Image
    hwnd = find_wow()
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, hh = r.right - r.left, r.bottom - r.top
    sdc = user32.GetDC(0)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, w, hh)
    gdi32.SelectObject(mdc, bmp)
    gdi32.BitBlt(mdc, 0, 0, w, hh, sdc, r.left, r.top, 0x00CC0020)
    buf = ctypes.create_string_buffer(w * hh * 4)

    class BMIH(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                    ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                    ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                    ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                    ("biClrImportant", ctypes.c_uint32)]
    bi = BMIH(40, w, -hh, 1, 32, 0, 0, 0, 0, 0, 0)
    gdi32.GetDIBits(mdc, bmp, 0, hh, buf, ctypes.byref(bi), 0)
    im = Image.frombuffer("RGB", (w, hh), buf.raw, "raw", "BGRX", 0, 1)
    png = f"D:/tdsh/wow/_shot{tag}.png"
    im.save(png)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(0, sdc)
    return png


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        ok = send_command(sys.argv[1])
        print("[OK] 已发送" if ok else "[FAIL] 未发送")
