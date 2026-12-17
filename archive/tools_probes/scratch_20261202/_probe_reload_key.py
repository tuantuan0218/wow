# -*- coding: utf-8 -*-
# _probe_reload_key.py — 逐个按键探测哪个是游戏内 reload 宏（判据=SavedVariables 重写）
import ctypes, ctypes.wintypes as wt, time, os, sys

user32 = ctypes.WinDLL('user32')
kernel32 = ctypes.WinDLL('kernel32')


class KI(ctypes.Structure):
    _fields_ = [('wVk', ctypes.c_ushort), ('wScan', ctypes.c_ushort), ('dwFlags', ctypes.c_uint),
                ('time', ctypes.c_uint), ('dwExtraInfo', ctypes.c_void_p)]


class U(ctypes.Union):
    _fields_ = [('ki', KI)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', ctypes.c_uint), ('u', U)]


user32.SendInput.restype = ctypes.c_uint


def tap(v):
    inp = INPUT(); inp.type = 1; inp.ki = KI(v, 0, 0, 0, None)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    time.sleep(0.05)
    inp = INPUT(); inp.type = 1; inp.ki = KI(v, 0, 2, 0, None)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    time.sleep(0.12)


HWND = user32.FindWindowW(None, '魔兽世界')
fg = user32.GetForegroundWindow()
if fg != HWND:
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    cur = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(cur, fg_tid, True)
    user32.ShowWindow(HWND, 9)
    user32.SetForegroundWindow(HWND)
    user32.AttachThreadInput(cur, fg_tid, False)
    time.sleep(0.8)
print('前台是游戏:', user32.GetForegroundWindow() == HWND)

SV = r'D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\PixelBridge.lua'
base = os.path.getmtime(SV)
print('SV 基线:', time.strftime('%H:%M:%S', time.localtime(base)))

# 候选键：(名字, VK)  注意不用 / , . （那些是 buff 键）
CANDS = [
    ('semicolon', 0xBA),
    ('backslash', 0xDC),
    ('rbracket', 0xDD),
    ('lbracket', 0xDB),
    ('grave', 0xC0),
    ('quote', 0xDE),
    ('F12', 0x7B),
    ('F11', 0x7A),
]
found = None
for name, vk in CANDS:
    print(f'--- {name} (vk={vk:#x}) ---')
    tap(vk)
    for _ in range(10):
        time.sleep(1)
        now = os.path.getmtime(SV)
        if now > base:
            print(f'  ✅ {name} 触发 reload！SV → {time.strftime("%H:%M:%S", time.localtime(now))}')
            found = (name, vk)
            break
    if found:
        break
    print('  ✗ 无变化')

print('结果:', found if found else '未找到 reload 宏键')
