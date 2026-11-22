# -*- coding: utf-8 -*-
# postmsg_test.py - PostMessage 后台按键测试：发 B（开背包），用户肉眼看背包是否打开
import ctypes, ctypes.wintypes as wt, subprocess, time

user32 = ctypes.WinDLL('user32')

# 找游戏窗口
hwnds = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def cb(hwnd, lparam):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == 22312 and user32.IsWindowVisible(hwnd):
        buf = ctypes.create_unicode_buffer(64)
        user32.GetWindowTextW(hwnd, buf, 64)
        if buf.value:
            hwnds.append((hwnd, buf.value))
    return True
user32.EnumWindows(cb, 0)
print('windows:', [(hex(h), t) for h, t in hwnds])
if not hwnds:
    print('no window'); raise SystemExit
hwnd = hwnds[0][0]

VK_B = 0x42
WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
scan = 0x30 << 16  # B 扫描码
lparam_dn = 1 | (scan) | (1 << 30)
lparam_up = 1 | (scan) | (1 << 30) | (1 << 31)
user32.PostMessageW(hwnd, WM_KEYDOWN, VK_B, lparam_dn)
time.sleep(0.06)
user32.PostMessageW(hwnd, WM_KEYUP, VK_B, lparam_up)
print('posted B. 背包开了 = 通道通')
