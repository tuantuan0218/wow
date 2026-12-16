# -*- coding: utf-8 -*-
# _bot_probe.py — T1 探测：向游戏注入 Enter→Ctrl+V→Enter 发送 ".bot help"，并截图
# 用法: python _bot_probe.py <pid> <png输出路径>
# 剪贴板由调用方(PowerShell)备份与恢复；本脚本只做按键与截图。
import sys, time, os, ctypes, ctypes.wintypes as wt

PID = int(sys.argv[1])
PNG = sys.argv[2]
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

u32 = ctypes.WinDLL('user32')
g32 = ctypes.WinDLL('gdi32')

def get_hwnd():
    hwnds = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == PID and u32.IsWindowVisible(h):
            r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
            hwnds.append((h, r.right - r.left, r.bottom - r.top))
        return True
    u32.EnumWindows(cb, 0)
    return max(hwnds, key=lambda x: x[1] * x[2])[0] if hwnds else None

def key(vk, mods=()):
    for m in mods:
        sc = u32.MapVirtualKeyW(m, 0)
        u32.keybd_event(m, sc, 0, 0)
        time.sleep(0.02)
    sc = u32.MapVirtualKeyW(vk, 0)
    u32.keybd_event(vk, sc, 0, 0)
    time.sleep(0.03)
    u32.keybd_event(vk, sc, 2, 0)
    time.sleep(0.02)
    for m in reversed(mods):
        sc = u32.MapVirtualKeyW(m, 0)
        u32.keybd_event(m, sc, 2, 0)
        time.sleep(0.02)

hwnd = get_hwnd()
if not hwnd:
    print('ERR no window'); sys.exit(1)
print(f'hwnd={hwnd}')

# 1) Enter 打开聊天框
key(0x0D); time.sleep(0.5)
# 2) Ctrl+V 粘贴 ".bot help"
key(0x56, mods=(0x11,)); time.sleep(0.4)
# 3) Enter 发送
key(0x0D); time.sleep(1.8)

# 4) 截图窗口
r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
w, hh = r.right - r.left, r.bottom - r.top
hdc = u32.GetWindowDC(hwnd); mem = g32.CreateCompatibleDC(hdc)
bmp = g32.CreateCompatibleBitmap(hdc, w, hh); g32.SelectObject(mem, bmp)
g32.BitBlt(mem, 0, 0, w, hh, hdc, 0, 0, 0x00CC0020)
class BMIH(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG),
                ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
bmi = BMIH(ctypes.sizeof(BMIH), w, -hh, 1, 24, 0, 0, 0, 0, 0, 0)
row = ((w * 3 + 3) // 4) * 4
buf = ctypes.create_string_buffer(row * hh)
g32.GetDIBits(mem, bmp, 0, hh, buf, ctypes.byref(bmi), 0)
from PIL import Image
img = Image.frombuffer('RGB', (w, hh), buf.raw, 'raw', 'BGR', row, 1)
img.save(PNG)
print(f'PNG saved {PNG} ({w}x{hh})')
