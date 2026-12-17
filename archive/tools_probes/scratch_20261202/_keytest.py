# -*- coding: utf-8 -*-
# _keytest.py — 键鼠注入诊断：验证哪种方式能打开 WoW 聊天框
#
# 背景：2026-11-26 首次用 SendInput(KEYEVENTF_UNICODE + VK_RETURN) 发 /run 失败
# （聊天框未打开，截图确认）。本脚本逐一验证：
#   A. SendInput VK_RETURN（无 scancode）
#   B. SendInput scancode 0x1C + KEYEVENTF_SCANCODE
#   C. 先鼠标点击聊天区域再发 Enter
#   D. keybd_event（老 API）
# 每步后截屏聊天区域，人工/程序判定是否出现输入框。
#
# 用法: python _keytest.py <pid>
import ctypes, ctypes.wintypes as wt, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
u32 = ctypes.WinDLL('user32', use_last_error=True)

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

VK_RETURN = 0x0D
SC_RETURN = 0x1C


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ctypes.POINTER(wt.ULONG))]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD),
                ('dwExtraInfo', ctypes.POINTER(wt.ULONG))]


class _U(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', wt.DWORD), ('u', _U)]


def _send(*items):
    arr = (INPUT * len(items))(*items)
    return u32.SendInput(len(items), arr, ctypes.sizeof(INPUT))


def ki(vk=0, sc=0, flags=0):
    i = INPUT(); i.type = INPUT_KEYBOARD
    i.ki.wVk = vk; i.ki.wScan = sc; i.ki.dwFlags = flags
    return i


def enter_vk():
    _send(ki(vk=VK_RETURN), ki(vk=VK_RETURN, flags=KEYEVENTF_KEYUP))


def enter_sc():
    _send(ki(sc=SC_RETURN, flags=KEYEVENTF_SCANCODE),
          ki(sc=SC_RETURN, flags=KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP))


def enter_old():
    u32.keybd_event(VK_RETURN, SC_RETURN, 0, 0)
    time.sleep(0.03)
    u32.keybd_event(VK_RETURN, SC_RETURN, KEYEVENTF_KEYUP, 0)


def click(x, y):
    u32.SetCursorPos(x, y)
    time.sleep(0.05)
    u32.mouse_event(0x0002, 0, 0, 0, 0)      # LEFTDOWN
    time.sleep(0.04)
    u32.mouse_event(0x0004, 0, 0, 0, 0)      # LEFTUP


def find_hwnd(pid):
    out = []
    EP = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(h, lp):
        p = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(h):
            r = wt.RECT()
            u32.GetWindowRect(h, ctypes.byref(r))
            out.append((h, r))
        return True
    u32.EnumWindows(EP(cb), 0)
    return max(out, key=lambda x: (x[1].right - x[1].left) *
                (x[1].bottom - x[1].top))


hwnd, r = find_hwnd(PID)
print(f'hwnd={hwnd:#x} rect=({r.left},{r.top})-({r.right},{r.bottom})')
u32.SetForegroundWindow(hwnd)
time.sleep(0.6)
print(f'foreground={u32.GetForegroundWindow():#x} (期望 {hwnd:#x})')

W = r.right - r.left
H = r.bottom - r.top

steps = [
    ('A: SendInput VK_RETURN', enter_vk),
    ('B: SendInput SCANCODE 0x1C', enter_sc),
    ('C: 点击聊天区 + VK_RETURN', lambda: (click(r.left + int(W * 0.12),
                                              r.top + int(H * 0.55)), time.sleep(0.3),
                                         enter_vk())),
    ('D: keybd_event 老 API', enter_old),
]

for name, fn in steps:
    print(f'--- {name} ---')
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.3)
    fn()
    time.sleep(0.7)
    # 抓聊天区域左上角一块，看是否出现输入框底框
    print(f'    done（请配合截图判定）')
    time.sleep(0.4)

print('\n全部发送完毕 —— 用 _shot.py 截屏确认聊天框状态')
