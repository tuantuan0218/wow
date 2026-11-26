# -*- coding: utf-8 -*-
# shot_wow.py — 对 WoW 窗口截图（PrintWindow PW_RENDERFULLCONTENT，兼容 DXGI）
# 用法: python tools/shot_wow.py [输出路径]
import ctypes, ctypes.wintypes as wt, sys, time, os

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')
gdi = ctypes.WinDLL('gdi32')

OUT = sys.argv[1] if len(sys.argv) > 1 else r'D:\tdsh\wow\_login_check.png'

def wow_pid():
    pids = wt.DWORD * 4096
    arr = pids(); need = wt.DWORD(0)
    psapi = ctypes.WinDLL('psapi')
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    for i in range(need.value // ctypes.sizeof(wt.DWORD)):
        pid = arr[i]
        if not pid:
            continue
        h = k32.OpenProcess(0x1000, False, pid)
        if not h:
            continue
        try:
            buf = ctypes.create_unicode_buffer(260)
            ln = wt.DWORD(260)
            if k32.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(ln)) \
               and buf.value.lower().endswith('\\wow.exe'):
                return pid
        finally:
            k32.CloseHandle(h)
    return None

pid = wow_pid()
if not pid:
    print('[!!] 无 Wow 进程'); sys.exit(2)

best = None
@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, lp):
    global best
    p = wt.DWORD(0)
    u32.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid and u32.IsWindowVisible(h):
        r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        area = (r.right - r.left) * (r.bottom - r.top)
        if best is None or area > best[1]:
            best = (h, area)
    return True
u32.EnumWindows(cb, 0)
if not best:
    print('[!!] 无可见窗口'); sys.exit(2)
hwnd = best[0]

u32.SetForegroundWindow(hwnd)
time.sleep(1.0)

r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
W, H = r.right - r.left, r.bottom - r.top
hdc = u32.GetWindowDC(hwnd)
mem = gdi.CreateCompatibleDC(hdc)
bmp = gdi.CreateCompatibleBitmap(hdc, W, H)
gdi.SelectObject(mem, bmp)
# PW_RENDERFULLCONTENT = 2 (Win8.1+，能抓 DWM/GPU 窗口)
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
print(f'[+] pid={pid} hwnd={hwnd:#x} {W}x{H} PrintWindow={ok} → {OUT}')
