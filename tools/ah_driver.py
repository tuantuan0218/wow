"""AH 交易驱动器：带前台硬校验的键鼠通道。

铁律（2026-11-30 实测教训）：
  · 键鼠事件打给"当前前台窗口"。游戏不在前台 = 命令泄进别的窗口
    （曾把 /dance 打进用户的 Edge）。每批按键前必须验证
    GetForegroundWindow() == wow_hwnd，失败绝不发。
  · 抢前台用 SwitchToThisWindow(hwnd, True)（记忆实证可靠），
    SetForegroundWindow / AttachThreadInput 都会败。
  · **DPI 铁律**：本机 150% 缩放（DPI 144）。进程不声明 DPI 感知时，
    SetCursorPos 的坐标会被系统再乘 1.5 → 鼠标点击全部错位（键盘不受影响，
    所以「键盘通、鼠标全废」的怪现象就是这么来的）。必须在导入 user32 前
    声明 DPI 感知。
  · 客户区坐标 → 屏幕坐标必须走 ClientToScreen，不能用 GetWindowRect 左上角
    （本机窗口边框偏移 7,30）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time

# ★ 必须在任何窗口/光标 API 之前声明 DPI 感知
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)   # PROCESS_PER_MONITOR_DPI_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
gdi32 = ctypes.windll.gdi32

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



# ── 鼠标（DPI 安全 + 命中校验）──────────────────────────────────────────────

def client_to_screen(hwnd, cx, cy):
    """客户区坐标 → 屏幕像素坐标（必须走 ClientToScreen）。"""
    pt = wt.POINT(int(cx), int(cy))
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    return pt.x, pt.y


def window_at(x, y):
    """屏幕坐标处最顶层窗口的 (hwnd, 类名, 标题)。用于防误点置顶窗口。"""
    h = user32.WindowFromPoint(wt.POINT(int(x), int(y)))
    if not h:
        return None, "", ""
    # WindowFromPoint 可能返回子窗口，取根窗口做比较
    root = user32.GetAncestor(h, 2) or h       # GA_ROOT=2
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(root, cls, 256)
    title = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(root, title, 256)
    return root, cls.value, title.value


def move_to(hwnd, cx, cy, verify=True) -> bool:
    """移动光标到客户区坐标。回读比对，验证 DPI 修复生效。"""
    x, y = client_to_screen(hwnd, cx, cy)
    user32.SetCursorPos(x, y)
    time.sleep(0.08)
    if verify:
        cur = wt.POINT()
        user32.GetCursorPos(ctypes.byref(cur))
        if abs(cur.x - x) > 2 or abs(cur.y - y) > 2:
            print(f"[FAIL] 光标回读不符：设→({x},{y}) 实→({cur.x},{cur.y})（DPI 未生效？）")
            return False
    return True


def click(hwnd, cx, cy, button="left", double=False) -> bool:
    """在客户区坐标点击。三重校验：前台、光标定位、WindowFromPoint 命中游戏。

    WindowFromPoint 必不可少：本机有一个置顶的 hs-script 面板（用户的炉石脚本），
    压在游戏窗口上面。屏幕坐标点击会落到它身上 → 误操作别人的界面。
    """
    if not is_foreground(hwnd):
        print(f"[ABORT] 游戏不在前台（当前前台 {user32.GetForegroundWindow()}），拒绝点击")
        return False
    x, y = client_to_screen(hwnd, cx, cy)
    hit, cls, title = window_at(x, y)
    if hit != hwnd:
        print(f"[ABORT] ({x},{y}) 命中的不是游戏窗口：hwnd={hit} class={cls!r} title={title!r}")
        return False
    if not move_to(hwnd, cx, cy):
        return False
    time.sleep(0.10)
    # 定位后再校验一次（防止移动过程中被抢）
    hit2, cls2, title2 = window_at(x, y)
    if hit2 != hwnd:
        print(f"[ABORT] 定位后命中变化：class={cls2!r} title={title2!r}")
        return False
    DOWN = 0x0002 if button == "left" else 0x0008
    UP = 0x0004 if button == "left" else 0x0010
    for _ in range(2 if double else 1):
        user32.mouse_event(DOWN, 0, 0, 0, 0)
        time.sleep(0.05)
        user32.mouse_event(UP, 0, 0, 0, 0)
        time.sleep(0.12)
    return True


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
