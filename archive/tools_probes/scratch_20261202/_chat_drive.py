# -*- coding: utf-8 -*-
# _chat_drive.py — PostMessage 键驱：开聊天框 → Ctrl+V 粘贴 → 回车发送
# 用法: python _chat_drive.py <pid> <命令文本> [条数间隔]
# 依赖：剪贴板已由外部 Set-Clipboard 写好文本
import ctypes, ctypes.wintypes as wt, time, sys

PID = int(sys.argv[1])
TEXT = sys.argv[2]
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.WinDLL('user32')

hwnds = []
@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, lp):
    pid = wt.DWORD(0)
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    if pid.value == PID and u32.IsWindowVisible(h):
        hwnds.append((u32.GetWindowTextLengthW(h), h))
    return True
u32.EnumWindows(cb, 0)
assert hwnds, '无可见窗口'
hwnd = max(hwnds)[1]
print(f'[+] hwnd={hwnd:#x}')

WM_KEYDOWN, WM_KEYUP = 0x100, 0x101
VK_RETURN, VK_CONTROL, VK_V = 0x0D, 0x11, 0x56
SCAN = {VK_RETURN: 0x1C, VK_CONTROL: 0x1D, VK_V: 0x2F}

def key(vk, down):
    lp = (SCAN[vk] << 16) | 1
    if not down:
        lp |= 0xC0000000
    u32.PostMessageW(hwnd, WM_KEYDOWN if down else WM_KEYUP, vk, lp)

# 回车开聊天框
key(VK_RETURN, True); key(VK_RETURN, False)
time.sleep(0.4)
# Ctrl+V 粘贴
key(VK_CONTROL, True)
time.sleep(0.05)
key(VK_V, True); key(VK_V, False)
time.sleep(0.05)
key(VK_CONTROL, False)
time.sleep(0.4)
# 回车发送
key(VK_RETURN, True); key(VK_RETURN, False)
time.sleep(0.3)
print('[OK] 已发送（回车→粘贴→回车）')
