# -*- coding: utf-8 -*-
# _reload_game.py — 前台强切 + 鼠标点聊天框 + 粘贴命令 + 回车（已验证通道）
import ctypes, ctypes.wintypes as wt, time, subprocess, sys

user32 = ctypes.WinDLL('user32')
kernel32 = ctypes.WinDLL('kernel32')


class MI(ctypes.Structure):
    _fields_ = [('dx', ctypes.c_long), ('dy', ctypes.c_long), ('mouseData', ctypes.c_uint),
                ('dwFlags', ctypes.c_uint), ('time', ctypes.c_uint), ('dwExtraInfo', ctypes.c_void_p)]


class KI(ctypes.Structure):
    _fields_ = [('wVk', ctypes.c_ushort), ('wScan', ctypes.c_ushort), ('dwFlags', ctypes.c_uint),
                ('time', ctypes.c_uint), ('dwExtraInfo', ctypes.c_void_p)]


class U(ctypes.Union):
    _fields_ = [('mi', MI), ('ki', KI)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', ctypes.c_uint), ('u', U)]


user32.SendInput.restype = ctypes.c_uint


def si(inp):
    return user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def tap(v):
    inp = INPUT(); inp.type = 1; inp.ki = KI(v, 0, 0, 0, None); si(inp)
    time.sleep(0.04)
    inp = INPUT(); inp.type = 1; inp.ki = KI(v, 0, 2, 0, None); si(inp)
    time.sleep(0.1)


CMD = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('D:') else '/reload'

HWND = user32.FindWindowW(None, '魔兽世界')
if not HWND:
    print('未找到游戏窗口')
    sys.exit(1)
fg = user32.GetForegroundWindow()
fg_tid = user32.GetWindowThreadProcessId(fg, None)
cur_tid = kernel32.GetCurrentThreadId()
user32.AttachThreadInput(cur_tid, fg_tid, True)
user32.ShowWindow(HWND, 9)
user32.BringWindowToTop(HWND)
user32.SetForegroundWindow(HWND)
user32.AttachThreadInput(cur_tid, fg_tid, False)
time.sleep(0.8)
if user32.GetForegroundWindow() != HWND:
    print('前台切换失败')
    sys.exit(1)

rc = wt.RECT()
user32.GetWindowRect(HWND, ctypes.byref(rc))
SW, SH = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
# 聊天输入框：左下角
cx = rc.left + 120
cy = rc.bottom - 18
ax = int(cx * 65535 / SW)
ay = int(cy * 65535 / SH)
inp = INPUT(); inp.type = 0; inp.mi = MI(ax, ay, 0, 0x0001 | 0x8000, 0, None); si(inp); time.sleep(0.3)
inp = INPUT(); inp.type = 0; inp.mi = MI(0, 0, 0, 0x0002, 0, None); si(inp); time.sleep(0.08)
inp = INPUT(); inp.type = 0; inp.mi = MI(0, 0, 0, 0x0004, 0, None); si(inp); time.sleep(0.5)

subprocess.run(['powershell', '-NoProfile', '-Command', f'Set-Clipboard -Value "{CMD}"'],
               capture_output=True, env={**__import__('os').environ, 'MSYS_NO_PATHCONV': '1'})
inp = INPUT(); inp.type = 1; inp.ki = KI(0x11, 0, 0, 0, None); si(inp)
tap(0x56)
inp = INPUT(); inp.type = 1; inp.ki = KI(0x11, 0, 2, 0, None); si(inp)
time.sleep(0.6)
tap(0x0D)
print(f'已发送: {CMD}（点 {cx},{cy}）')
