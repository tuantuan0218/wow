# -*- coding: utf-8 -*-
# shot_winn.py — 对指定 PID 的窗口截图（PrintWindow PW_RENDERFULLCONTENT）
# 用法: python tools/shot_winn.py <pid> [输出路径] [窗口标题过滤]
import ctypes, ctypes.wintypes as wt, sys, time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.WinDLL('user32')
gdi = ctypes.WinDLL('gdi32')

PID = int(sys.argv[1])
OUT = sys.argv[2] if len(sys.argv) > 2 else r'D:\tdsh\wow\_bnet.png'
TITLE_F = sys.argv[3] if len(sys.argv) > 3 else ''

wins = []
@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, lp):
    p = wt.DWORD(0)
    u32.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == PID and u32.IsWindowVisible(h):
        r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        t = ctypes.create_unicode_buffer(128)
        u32.GetWindowTextW(h, t, 128)
        wins.append((h, t.value, r.right - r.left, r.bottom - r.top))
    return True
u32.EnumWindows(cb, 0)
if not wins:
    print('[!!] 无可见窗口'); sys.exit(2)
for w in wins:
    print(f'hwnd={w[0]:#x} title={w[1]!r} {w[2]}x{w[3]}')
# 选最大的
hwnd, title, W, H = max(wins, key=lambda x: x[2] * x[3])
u32.SetForegroundWindow(hwnd)
time.sleep(0.8)
r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
W, H = r.right - r.left, r.bottom - r.top
hdc = u32.GetWindowDC(hwnd)
mem = gdi.CreateCompatibleDC(hdc)
bmp = gdi.CreateCompatibleBitmap(hdc, W, H)
gdi.SelectObject(mem, bmp)
ok = u32.PrintWindow(hwnd, mem, 2)
class BMIH(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG),
                ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
bmi = BMIH(ctypes.sizeof(BMIH), W, -H, 1, 24, 0, 0, 0, 0, 0, 0)
row = ((W * 3 + 3) // 4) * 4
buf = ctypes.create_string_buffer(row * H)
gdi.GetDIBits(mem, bmp, 0, H, buf, ctypes.byref(bmi), 0)
with open(OUT, 'wb') as f:
    off = ctypes.sizeof(BMIH) + 14
    f.write(b'BM' + (off + row * H).to_bytes(4, 'little') + b'\0\0\0\0' + off.to_bytes(4, 'little'))
    f.write(bytes(bmi))
    f.write(buf.raw)
print(f'[+] title={title!r} {W}x{H} PrintWindow={ok} → {OUT}')
