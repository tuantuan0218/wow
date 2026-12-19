#!/usr/bin/env python3
"""uu_restore.py — 把 UU远程 主窗拉到前台并自动点「端口映射」重新激活规则。
用法: python tools/uu_restore.py
"""
import ctypes, time
user32 = ctypes.windll.user32
try: user32.SetProcessDPIAware()
except Exception: pass

# 找「网易UU远程」主窗
hwnd = None
@ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def _cb(h, l):
    global hwnd
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, buf, 256)
    if buf.value == '网易UU远程' and user32.IsWindowVisible(h):
        hwnd = h
    return True
user32.EnumWindows(_cb, 0)
if not hwnd:
    print("UU_MAIN_NOT_FOUND"); raise SystemExit(1)

k32 = ctypes.windll.kernel32
fg = user32.GetForegroundWindow()
tid_fg = user32.GetWindowThreadProcessId(fg, None)
tid_self = k32.GetCurrentThreadId()
user32.AttachThreadInput(tid_self, tid_fg, True)
user32.ShowWindow(hwnd, 9)          # SW_RESTORE
time.sleep(0.5)
user32.SetWindowPos(hwnd, -1, 0, 0, 1380, 1020, 0x0040)  # TOPMOST
user32.SetForegroundWindow(hwnd)
user32.AttachThreadInput(tid_self, tid_fg, False)
time.sleep(1.2)

# OCR 找「端口映射」按钮（窗口内坐标）
import mss
from rapidocr_onnxruntime import RapidOCR
with mss.mss() as sct:
    img = sct.grab({"left": 0, "top": 0, "width": 1380, "height": 1020})
    mss.tools.to_png(img.rgb, img.size, output=r"D:\tdsh\wow\.longtask\uu_restore_shot.png")
ocr = RapidOCR()
result, _ = ocr(r"D:\tdsh\wow\.longtask\uu_restore_shot.png")
target = None
for item in (result or []):
    if '端口映射' in item[1] or '端口' in item[1]:
        x = int((item[0][0][0] + item[0][2][0]) / 2)
        y = int((item[0][0][1] + item[0][2][1]) / 2)
        target = (x, y); break
if not target:
    print("PM_BTN_NOT_FOUND"); raise SystemExit(1)
import pyautogui
pyautogui.click(target[0], target[1])
time.sleep(2.5)
print(f"PM_CLICKED at {target}")
