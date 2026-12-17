# -*- coding: utf-8 -*-
# _shot.py — 截取游戏窗口画面
import ctypes, ctypes.wintypes as wt, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
OUT = sys.argv[2] if len(sys.argv) > 2 else 'game_shot.png'

u32 = ctypes.WinDLL('user32'); g32 = ctypes.WinDLL('gdi32')
hwnds = []
@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, lp):
    p = wt.DWORD(0); u32.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == PID and u32.IsWindowVisible(h):
        r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        hwnds.append((h, r.right - r.left, r.bottom - r.top, r))
    return True
u32.EnumWindows(cb, 0)
if not hwnds:
    sys.exit('无可见窗口')
hwnd, w, hh, r = max(hwnds, key=lambda x: x[1] * x[2])
print(f'hwnd={hwnd:#x} {w}x{hh} at ({r.left},{r.top})')

# 置前
u32.SetForegroundWindow(hwnd)
import time; time.sleep(0.5)

hdc_screen = u32.GetDC(0)
hdc_mem = g32.CreateCompatibleDC(hdc_screen)
bmp = g32.CreateCompatibleBitmap(hdc_screen, w, hh)
g32.SelectObject(hdc_mem, bmp)
g32.BitBlt(hdc_mem, 0, 0, w, hh, hdc_screen, r.left, r.top, 0x00CC0020)

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG),
                ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
class BITMAPINFO(ctypes.Structure):
    _fields_ = [('bmiHeader', BITMAPINFOHEADER), ('bmiColors', wt.DWORD * 3)]

bi = BITMAPINFO()
bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
bi.bmiHeader.biWidth = w
bi.bmiHeader.biHeight = -hh
bi.bmiHeader.biPlanes = 1
bi.bmiHeader.biBitCount = 32
bi.bmiHeader.biCompression = 0
buf = ctypes.create_string_buffer(w * hh * 4)
g32.GetDIBits(hdc_mem, bmp, 0, hh, buf, ctypes.byref(bi), 0)

# 写 PNG（用 PIL 若有）
try:
    from PIL import Image
    img = Image.frombuffer('RGBA', (w, hh), buf, 'raw', 'BGRA', 0, 1)
    img.convert('RGB').save(OUT)
    print(f'已保存 {OUT}')
except ImportError:
    raw = OUT.replace('.png', '.raw')
    open(raw, 'wb').write(buf)
    print(f'无 PIL，已保存原始像素 {raw} ({w}x{hh})')

g32.DeleteObject(bmp); g32.DeleteDC(hdc_mem); u32.ReleaseDC(0, hdc_screen)