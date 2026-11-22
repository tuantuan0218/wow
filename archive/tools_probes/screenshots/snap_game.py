# -*- coding: utf-8 -*-
# snap_game.py - PrintWindow 截图（被动，不抢焦点不碰输入）
import ctypes, ctypes.wintypes as wt, subprocess, sys, time
user32 = ctypes.WinDLL("user32")
gdi32 = ctypes.WinDLL("gdi32")

pid_out = subprocess.run(["powershell","-NoProfile","-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip()
gp = int(pid_out)
result = []
EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, l):
    p = wt.DWORD(0)
    user32.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == gp and user32.IsWindowVisible(h):
        rc = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(rc))
        if rc.right-rc.left > 400:
            result.append((h, rc))
    return True
user32.EnumWindows(EnumProc(cb), 0)
if not result:
    print("no window"); sys.exit(1)
hwnd, rc = result[0]
w, h = rc.right-rc.left, rc.bottom-rc.top
hdc = user32.GetDC(hwnd)
memdc = gdi32.CreateCompatibleDC(hdc)
bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
gdi32.SelectObject(memdc, bmp)
ok = user32.PrintWindow(hwnd, memdc, 2)
class BMIH(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", ctypes.c_ushort), ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_long), ("biYPelsPerMeter", ctypes.c_long),
                ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]
header_len = ctypes.sizeof(ctypes.c_uint32)*2 + ctypes.sizeof(BMIH)
buf = ctypes.create_string_buffer(header_len + w*h*4)
gdi32.GetDIBits(memdc, bmp, 0, h, ctypes.byref(buf, header_len), ctypes.byref(buf), 0)
from PIL import Image
im = Image.frombuffer("RGBA", (w, h), bytes(buf)[header_len:], "raw", "BGRA", 0, 1)
im = im.transpose(Image.FLIP_TOP_BOTTOM).convert("RGB")
# 缩小保存全图 + 中心区
im.resize((w//2, h//2)).save(r"D:\tdsh\wow\tools\snap_full.png")
cx, cy = w//2, h//2
im.crop((cx-300, cy-260, cx+300, cy-40)).save(r"D:\tdsh\wow\tools\snap_center.png")
print(f"ok={ok} {w}x{h} saved snap_full/snap_center")
gdi32.DeleteObject(bmp); gdi32.DeleteDC(memdc); user32.ReleaseDC(hwnd, hdc)