# -*- coding: utf-8 -*-
# send_key.py — SendInput 硬件级发键（PostMessage 被客户端拦时的替代通道）
# 用法：
#   python send_key.py <pid> key <vk_hex>        单键
#   python send_key.py <pid> text <string>       打一段文字（含 Enter 提交选项）
#   python send_key.py <pid> chat <command>      开聊天框 → 输入命令 → Enter（用于 /run）
import ctypes, ctypes.wintypes as wt, sys, time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
user32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')

PID = int(sys.argv[1])
MODE = sys.argv[2]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wt.DWORD), ('ki', KEYBDINPUT)]


def wins_of(pid):
    out = []
    CB = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(h, lp):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h) and user32.GetWindowTextLengthW(h) > 0:
            rc = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(rc))
            # 只取大窗口（游戏主窗口），排除 IME/隐藏窗
            if rc.right - rc.left > 300 and rc.bottom - rc.top > 300:
                out.append(h)
        return True

    user32.EnumWindows(CB(cb), 0)
    return out


def focus(hwnd):
    fg = user32.GetForegroundWindow()
    cur = k32.GetCurrentThreadId()
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    tgt_tid = user32.GetWindowThreadProcessId(hwnd, None)
    user32.AttachThreadInput(cur, fg_tid, True)
    user32.AttachThreadInput(cur, tgt_tid, True)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    user32.AttachThreadInput(cur, tgt_tid, False)
    user32.AttachThreadInput(cur, fg_tid, False)
    time.sleep(0.4)
    return user32.GetForegroundWindow() == hwnd


def send_vk(vk, down=True):
    inp = INPUT(1, KEYBDINPUT(vk, 0, 0 if down else 2, 0, None))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def press(vk, hold=0.03):
    send_vk(vk, True)
    time.sleep(hold)
    send_vk(vk, False)
    time.sleep(0.03)


def send_char(ch):
    r = user32.VkKeyScanW(ord(ch))
    if r == -1:
        return False
    vk = r & 0xFF
    shift = (r >> 8) & 1
    if shift:
        send_vk(0x10, True)
    send_vk(vk, True)
    time.sleep(0.012)
    send_vk(vk, False)
    if shift:
        send_vk(0x10, False)
    time.sleep(0.012)
    return True


def send_text(s):
    for ch in s:
        send_char(ch)


hwnds = wins_of(PID)
if not hwnds:
    print('[!] 无游戏主窗口')
    sys.exit(1)
hwnd = hwnds[0]
print(f'[+] hwnd={hwnd:#x}')
if not focus(hwnd):
    print('[!] 前置失败')
    sys.exit(2)
print('[+] 已前置')

if MODE == 'key':
    press(int(sys.argv[3], 16))
    print('[+] key sent')
elif MODE == 'text':
    send_text(' '.join(sys.argv[3:]))
    print('[+] text sent')
elif MODE == 'chat':
    cmd = ' '.join(sys.argv[3:])
    press(0x0D)          # Enter 开聊天
    time.sleep(0.35)
    send_text(cmd)
    time.sleep(0.2)
    press(0x0D)          # Enter 发送
    print(f'[+] chat sent: {cmd}')
else:
    print('用法: send_key.py <pid> key|text|chat <args>')
    sys.exit(1)
