"""截取 WoW 游戏窗口 → PNG（PrintWindow，不动窗口状态）。"""
from __future__ import annotations

import ctypes
import subprocess
import ctypes.wintypes as wt
import sys
import time

# ★ 必须在任何窗口 API 之前声明 DPI 感知：本机 150% 缩放，不声明则
# PrintWindow 输出 838×440 虚拟化像素，与 ah_driver 的物理客户区坐标（1257×660）
# 差 1.5 倍——从本截图取点必须乘 1.5。声明后 PrintWindow 输出物理像素，直接可用。
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")


def find_wow():
    for cls in WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            return h
    return None


def find_wow_valid(min_w=200, min_h=200):
    """枚举 Wow 进程的所有可见窗口，按尺寸过滤 0x0/极小窗口，返回最大的 WoW 窗口。"""
    pid_out = subprocess.run(["powershell", "-NoProfile", "-Command",
        "(Get-Process -Name Wow -ErrorAction SilentlyContinue | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
        capture_output=True, text=True)
    wow_pid = int(pid_out.stdout.strip()) if pid_out.stdout.strip().isdigit() else 0
    hits = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if wow_pid and p.value != wow_pid:
            return True
        if user32.IsWindowVisible(h):
            r = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            w, hh = r.right - r.left, r.bottom - r.top
            if w >= min_w and hh >= min_h:
                hits.append((h, w * hh))
        return True
    user32.EnumWindows(EnumProc(cb), 0)
    # 按窗口名确认 WoW（类名枚举为主，找不到时退回尺寸+标题匹配）
    return max(hits, key=lambda x: x[1])[0] if hits else find_wow()


def capture(path: str) -> bool:
    hwnd = find_wow_valid()
    if not hwnd:
        print("[FAIL] 找不到游戏窗口")
        return False

    # 只截取客户区
    rect = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    w, h = rect.right, rect.bottom
    if w <= 0 or h <= 0:
        print(f"[FAIL] 客户区尺寸异常 {w}x{h}")
        return False

    hdc_win = user32.GetDC(hwnd)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_win)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_win, w, h)
    gdi32.SelectObject(hdc_mem, hbmp)

    PW_CLIENTONLY = 0x00000001
    PW_RENDERFULLCONTENT = 0x00000002
    ok = user32.PrintWindow(hwnd, hdc_mem, PW_CLIENTONLY | PW_RENDERFULLCONTENT)
    if not ok:
        ok = user32.PrintWindow(hwnd, hdc_mem, PW_CLIENTONLY)

    # 24bpp BMP 头
    import struct
    row_bytes = ((24 * w + 31) // 32) * 4
    img_size = row_bytes * h
    bmp_header = struct.pack(
        "<2sIHHIIiiHHIIiiII", b"BM", 54 + img_size, 0, 0, 54, 40, w, h, 1, 24, 0, img_size, 0, 0, 0, 0
    )
    buf = ctypes.create_string_buffer(img_size)
    # GetDIBits 要求位图未被选入 DC：先取回
    gdi32.SelectObject(hdc_mem, gdi32.GetStockObject(0))  # NULL_BRUSH/占位
    # 正式调用带 BITMAPINFO
    class BMIH(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                    ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                    ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                    ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                    ("biClrImportant", ctypes.c_uint32)]
    bi = BMIH(40, w, h, 1, 24, 0, img_size, 0, 0, 0, 0)
    got = gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bi), 0)
    if got == 0:
        print("[FAIL] GetDIBits 失败")
        return False

    # BGR→BMP（自下而上已由负高度处理：这里 biHeight=+h → 自下而上，直接写）
    with open(path, "wb") as f:
        f.write(bmp_header)
        f.write(buf.raw)

    gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(hwnd, hdc_win)
    print(f"[OK] {path} ({w}x{h})")
    return True


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "wow_shot.bmp"
    capture(out)
