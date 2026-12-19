# -*- coding: utf-8 -*-
# _atomic_send.py — 原子化：抢前台→立即 SendInput 发键（对抗 Orca/Chrome 抢前台）
# 用法: python _atomic_send.py <hwnd> <cmd>
# 原理: AttachThreadInput 抢前台 + SendInput(x64 40字节 INPUT) + 剪贴板 Ctrl+V
import ctypes, ctypes.wintypes as wt, time, sys
import win32clipboard

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ctypes.c_void_p)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD), ('dwExtraInfo', ctypes.c_void_p)]

class INPUTunion(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT)]

class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', wt.DWORD), ('u', INPUTunion)]

assert ctypes.sizeof(INPUT) == 40, f'INPUT 必须 40 字节, 实际 {ctypes.sizeof(INPUT)}'

def tap(vk):
    down = INPUT(type=1)
    down.ki = KEYBDINPUT(vk, u32.MapVirtualKeyW(vk, 0), 0, 0, None)
    up = INPUT(type=1)
    up.ki = KEYBDINPUT(vk, u32.MapVirtualKeyW(vk, 0), 2, 0, None)
    arr = (INPUT * 2)(down, up)
    n = u32.SendInput(2, arr, ctypes.sizeof(INPUT))
    return n

def grab_fg(hwnd):
    fg = u32.GetForegroundWindow()
    fgT = u32.GetWindowThreadProcessId(fg, None)
    gT = u32.GetWindowThreadProcessId(hwnd, None)
    me = k32.GetCurrentThreadId()
    u32.AttachThreadInput(me, fgT, True)
    u32.AttachThreadInput(me, gT, True)
    u32.BringWindowToTop(hwnd)
    ok = u32.SetForegroundWindow(hwnd)
    u32.SetFocus(hwnd)
    u32.AttachThreadInput(me, fgT, False)
    u32.AttachThreadInput(me, gT, False)
    return ok

def set_clip(text):
    win32clipboard.OpenClipboard()
    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
    win32clipboard.CloseClipboard()

def send_cmd(hwnd, cmd):
    grab_fg(hwnd)
    time.sleep(0.15)
    tap(0x0D)          # Enter 开聊天框
    time.sleep(0.5)
    grab_fg(hwnd)      # 再抢一次（防中途被抢）
    time.sleep(0.1)
    set_clip(cmd)
    time.sleep(0.1)
    u32.keybd_event(0x11, 0, 0, 0); time.sleep(0.04)
    tap(0x56)          # V
    u32.keybd_event(0x11, 0, 2, 0)
    time.sleep(0.5)
    grab_fg(hwnd)
    time.sleep(0.1)
    tap(0x0D)          # Enter 执行
    time.sleep(0.8)

def main():
    hwnd = int(sys.argv[1], 0)
    cmd = sys.argv[2]
    for i in range(3):   # 最多重试 3 轮（每轮重新抢前台）
        send_cmd(hwnd, cmd)
        fg = u32.GetForegroundWindow()
        if fg == hwnd:
            print(f'OK round={i} fg=游戏')
            return 0
        time.sleep(1)
    print('FAIL: 前台始终不归游戏')
    return 2

if __name__ == '__main__':
    sys.exit(main())
