# -*- coding: utf-8 -*-
# _send_reload.py — 前台强切 + SendInput 发 /reload（用户授权抢前台）
import ctypes, time, subprocess, sys

user32 = ctypes.WinDLL('user32')
kernel32 = ctypes.WinDLL('kernel32')


class KI(ctypes.Structure):
    _fields_ = [('wVk', ctypes.c_ushort), ('wScan', ctypes.c_ushort),
                ('dwFlags', ctypes.c_uint), ('time', ctypes.c_uint),
                ('dwExtraInfo', ctypes.c_void_p)]


class MI(ctypes.Structure):
    _fields_ = [('dx', ctypes.c_long), ('dy', ctypes.c_long), ('mouseData', ctypes.c_uint),
                ('dwFlags', ctypes.c_uint), ('time', ctypes.c_uint), ('dwExtraInfo', ctypes.c_void_p)]


class U(ctypes.Union):
    _fields_ = [('ki', KI), ('mi', MI)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', ctypes.c_uint), ('u', U)]


user32.SendInput.restype = ctypes.c_uint


def vk(vk_code, up=False):
    inp = INPUT(); inp.type = 1
    inp.ki = KI(vk_code, 0, 2 if up else 0, 0, None)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def tap(vk_code, delay=0.09):
    vk(vk_code); time.sleep(0.04); vk(vk_code, True); time.sleep(delay)


def focus_game():
    HWND = user32.FindWindowW(None, '魔兽世界')
    if not HWND:
        return 0
    fg = user32.GetForegroundWindow()
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    cur_tid = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(cur_tid, fg_tid, True)
    user32.ShowWindow(HWND, 9)
    user32.BringWindowToTop(HWND)
    user32.SetForegroundWindow(HWND)
    user32.SetFocus(HWND)
    user32.AttachThreadInput(cur_tid, fg_tid, False)
    time.sleep(0.6)
    return HWND


HWND = focus_game()
if not HWND:
    print('未找到游戏窗口')
    sys.exit(1)
print('前台:', user32.GetForegroundWindow() == HWND)

# cmd 不走 argv（MSYS 会把 /reload 转成 D:/Git/reload）——从文件读或默认
cmd = '/reload'
if len(sys.argv) > 1 and not sys.argv[1].startswith('D:'):
    cmd = sys.argv[1]
subprocess.run(['powershell', '-NoProfile', '-Command', f'Set-Clipboard -Value "{cmd}"'], capture_output=True, env={**__import__("os").environ, "MSYS_NO_PATHCONV": "1", "MSYS2_ARG_CONV_EXCL": "*"})
tap(0x0D)          # Enter 开聊天框
time.sleep(0.6)
vk(0x11); tap(0x56); vk(0x11, True)  # Ctrl+V
time.sleep(0.6)
tap(0x0D)          # Enter 发送
print(f'已发送: {cmd}')
time.sleep(2)
