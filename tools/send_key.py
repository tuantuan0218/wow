# -*- coding: utf-8 -*-
# send_key.py — SendInput 硬件级发键（PostMessage 被客户端拦时的替代通道）
# 用法：
#   python send_key.py <pid> key <vk_hex>
#   python send_key.py <pid> text <string>
#   python send_key.py <pid> chat <command>      开聊天框 → 输入 → Enter（/run 用）
#   python send_key.py <pid> selftest            结构性自检（不发键，只验证 SendInput 可用）
#
# ★2026-11-28 修正：INPUT 结构体在 x64 必须 40 字节（type + union{MOUSEINPUT(32)/KEYBDINPUT(24)/HARDWAREINPUT}）。
#   旧版漏了 union，struct 只有 32 字节 → SendInput 返回 0（全静默失败），
#   曾被误判为「游戏拦截合成输入」。必须检查 SendInput 返回值。
import ctypes, ctypes.wintypes as wt, sys, time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
user32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')

ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD), ('dwExtraInfo', ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [('uMsg', wt.DWORD), ('wParamL', wt.WORD), ('wParamH', wt.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [('mi', MOUSEINPUT), ('ki', KEYBDINPUT), ('hi', HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', wt.DWORD), ('u', _INPUTUNION)]


user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wt.UINT

_KEYEVENTF_KEYUP = 0x0002


def _send(vk, down):
    inp = INPUT(type=1)
    inp.ki.wVk = vk
    inp.ki.wScan = user32.MapVirtualKeyW(vk, 0)
    inp.ki.dwFlags = 0 if down else _KEYEVENTF_KEYUP
    n = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    if n != 1:
        raise OSError(f'SendInput 失败（返回 {n}，期望 1）vk={vk:#x} down={down}')
    return n


def press(vk, hold=0.004):
    """硬件级按键。hold 是 keydown→keyup 间隔——游戏只要几毫秒就能识别，
    原 30ms 纯属浪费（实测 press 总耗时 63ms 里 60ms 是这两个 sleep）。"""
    _send(vk, True)
    time.sleep(hold)
    _send(vk, False)
    time.sleep(0.002)


def send_char(ch):
    r = user32.VkKeyScanW(ord(ch))
    if r == -1:
        return False
    vk = r & 0xFF
    shift = (r >> 8) & 1
    if shift:
        _send(0x10, True)
    _send(vk, True)
    time.sleep(0.012)
    _send(vk, False)
    if shift:
        _send(0x10, False)
    time.sleep(0.012)
    return True


def send_text(s):
    for ch in s:
        send_char(ch)


def wins_of(pid):
    out = []
    CB = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(h, lp):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h) and user32.GetWindowTextLengthW(h) > 0:
            rc = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(rc))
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


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    PID = int(sys.argv[1])
    MODE = sys.argv[2]

    if MODE == 'selftest':
        print(f'INPUT sizeof = {ctypes.sizeof(INPUT)}（x64 应为 40）')
        n = _send(0xA0, True)   # LShift 按下
        _send(0xA0, False)
        print(f'SendInput 返回 {n} → {"可用" if n == 1 else "不可用"}')
        return 0

    hwnds = wins_of(PID)
    if not hwnds:
        print('[!] 无游戏主窗口')
        return 1
    hwnd = hwnds[0]
    print(f'[+] hwnd={hwnd:#x}')
    if not focus(hwnd):
        print('[!] 前置失败（窗口可能不在前台；仍继续尝试发送）')
    else:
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
        print(__doc__)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
